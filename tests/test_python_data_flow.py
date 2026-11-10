"""Python entity-flow extraction must enter its owner and preserve source spans."""

from graphician.core import Graph, Node, NodeKind
from graphician.extraction.data_flow import extract_data_flow, extract_params


def extract(source):
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    flows = extract_data_flow(graph, owner, source, source_path="app.py")
    return graph, flows


def test_full_python_function_emits_assignment_and_parameter_flows():
    _, flows = extract("def work(left, right):\n    value = left + right\n    return left\n")
    assert {(edge.source_name, edge.target_name, edge.flow_type) for edge in flows} >= {
        ("left", "value", "param_flow"), ("right", "value", "param_flow"),
        ("work", "value", "assignment"), ("left", "return_value", "return_flow"),
    }
    assert {edge.source_text for edge in flows if edge.target_name == "value"} == {
        "value = left + right"}


def test_python_body_walks_branches_but_excludes_nested_deferred_scopes():
    graph, flows = extract('''def work(value):
    if value:
        visible = value
    def nested():
        hidden = value
        return value
    class Local:
        hidden = value
    callback = lambda: value
''')
    assert any(edge.target_name == "visible" for edge in flows)
    assert not any(node.name == "hidden" for _, node in graph.nodes())
    assert not any(edge.target_name == "return_value" for edge in flows)
    assert not any(edge.source_name == "value" and edge.target_name == "callback" for edge in flows)


def test_assignment_source_uses_exclusive_utf8_byte_ranges():
    _, flows = extract("def work(café):\n    résultat = café\n")
    assert any(edge.target_name == "résultat" for edge in flows)
    assert all(edge.source_text == "résultat = café" for edge in flows)


def test_parameter_reads_are_identifiers_not_substrings_or_attribute_labels():
    _, flows = extract('''def work(key):
    text = "key"
    longer = keyboard
    field = object.key
    named = call(key=1)
    actual = key
''')
    assert {edge.target_name for edge in flows if edge.source_name == "key"} == {"actual"}


def test_body_fragment_does_not_enter_a_different_nested_function():
    graph, flows = extract("visible = 1\ndef nested():\n    hidden = 2\n")
    assert any(edge.target_name == "visible" for edge in flows)
    assert not any(node.name == "hidden" for _, node in graph.nodes())


def test_python_dependency_chain_follows_local_variable_renames_to_return():
    _, flows = extract("def work(source):\n    value = source\n    renamed = value\n    return renamed\n")
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("source", "value"), ("value", "renamed"), ("renamed", "return_value")}


def test_reassigned_parameter_returns_local_value_without_direct_parameter_flow():
    _, flows = extract("def work(value):\n    value = 42\n    return value\n")
    returned = [edge for edge in flows if edge.target_kind == "return_value"]
    assert any(edge.source_name == "value" and edge.source_kind == "variable" for edge in returned)
    assert not any(edge.source_kind == "param" for edge in returned)


def test_prior_graph_variable_nodes_do_not_make_future_definitions_visible():
    source = "def work():\n    early = later\n    later = 1\n    return early\n"
    graph, _ = extract(source)
    owner = graph.find_by_qname("file::app.py::work")
    assert extract_data_flow(graph, owner, source, source_path="app.py") == []
    early = graph.find_by_qname("var::file::app.py::work::early")
    later = graph.find_by_qname("var::file::app.py::work::later")
    assert early is not None and later is not None
    assert not any(target == early for target, _ in graph.out_neighbors(later))


def test_conditional_parameter_assignment_preserves_both_possible_return_origins():
    _, flows = extract("def work(value, flag):\n    if flag:\n        value = 42\n    return value\n")
    assert {edge.source_kind for edge in flows
            if edge.source_name == "value" and edge.target_name == "return_value"} == {"param", "variable"}


def test_all_branch_arms_assigning_parameter_replace_its_incoming_origin():
    _, flows = extract('''def work(value, flag, other):
    if flag:
        value = 1
    elif other:
        value = 2
    else:
        value = 3
    return value
''')
    assert {edge.source_kind for edge in flows
            if edge.source_name == "value" and edge.target_name == "return_value"} == {"variable"}


def test_disjoint_branch_arms_do_not_share_local_definition_state():
    _, flows = extract('''def work(flag):
    if flag:
        first = 1
    else:
        second = first
''')
    assert not any(edge.source_name == "first" and edge.target_name == "second" for edge in flows)


def test_zero_iteration_loop_preserves_incoming_parameter_origin():
    _, flows = extract('''def work(value, flag):
    while flag:
        value = 42
    return value
''')
    assert {edge.source_kind for edge in flows
            if edge.source_name == "value" and edge.target_name == "return_value"} == {"param", "variable"}


def test_augmented_assignment_reads_target_and_rhs_before_writing():
    _, flows = extract("def work(total, delta):\n    total += delta\n    return total\n")
    assert {edge.source_name for edge in flows if edge.target_name == "total"
            and edge.source_kind == "param"} == {"total", "delta"}
    assert any(edge.source_kind == "variable" and edge.source_name == "total"
               and edge.target_name == "return_value" for edge in flows)
    _, list_flows = extract("def work(total, delta):\n    total += [delta]\n")
    assert {edge.source_name for edge in list_flows if edge.source_kind == "param"} == {"total", "delta"}


def test_chained_and_unpacking_assignments_keep_each_named_target():
    _, flows = extract('''def work(source, values):
    first = second = source
    [head, *tail] = values
    _private = first
    return second
''')
    dependencies = {(edge.source_name, edge.target_name) for edge in flows}
    assert dependencies >= {("source", "first"), ("source", "second"),
                            ("values", "head"), ("values", "tail"), ("first", "_private"),
                            ("second", "return_value")}


def test_unpacking_uses_incoming_values_before_updating_any_target():
    _, flows = extract("def work(left, right):\n    left, right = right, left\n")
    assert {edge.source_name for edge in flows if edge.target_name == "right"
            and edge.source_kind == "param"} == {"left"}
    assert {edge.source_name for edge in flows if edge.target_name == "left"
            and edge.source_kind == "param"} == {"right"}


def test_multiline_decorated_signature_uses_formal_names_not_default_expressions():
    source = '''@decorate("example")
async def work(
    value: dict[str, tuple[int, int]],
    /,
    more=(1, 2),
    *items: str,
    _label="value,more",
    **options: object,
):
    copied = value
    return options
'''
    assert extract_params(source, "app.py") == ["value", "more", "items", "_label", "options"]
    _, flows = extract(source)
    assert any(edge.source_name == "value" and edge.target_name == "copied" for edge in flows)
    assert any(edge.source_name == "options" and edge.target_name == "return_value" for edge in flows)


def test_keyword_only_separators_and_receiver_names_are_not_discarded():
    assert extract_params("def work(self, cls, *, _value=None): pass", "app.py") == [
        "self", "cls", "_value"]


def test_body_fragment_does_not_borrow_parameters_from_nested_definition():
    assert extract_params("visible = 1\ndef nested(hidden):\n    return hidden", "app.py") == []


def test_unreachable_assignments_after_return_do_not_create_flow_nodes():
    graph, _ = extract("def work(value):\n    return value\n    unreachable = value\n")
    assert not any(node.name == "unreachable" for _, node in graph.nodes())


def test_returning_branch_does_not_weaken_definite_assignment_on_surviving_path():
    _, flows = extract('''def work(value, flag):
    if flag:
        return 0
    else:
        value = 42
    return value
''')
    assert any(edge.source_kind == "variable" and edge.source_name == "value"
               and edge.target_name == "return_value" for edge in flows)
    assert not any(edge.source_kind == "param" and edge.source_name == "value" for edge in flows)


def test_all_branch_arms_returning_stop_following_block_statements():
    graph, _ = extract('''def work(value, flag):
    if flag:
        return value
    else:
        return 0
    unreachable = value
''')
    assert not any(node.name == "unreachable" for _, node in graph.nodes())


def test_return_inside_optional_loop_does_not_make_following_code_unreachable():
    graph, flows = extract('''def work(value, flag):
    while flag:
        return 0
    reachable = value
    return reachable
''')
    assert any(node.name == "reachable" for _, node in graph.nodes())
    assert any(edge.source_name == "value" and edge.target_name == "reachable" for edge in flows)


def test_return_inside_with_statement_stops_following_statements():
    graph, _ = extract('''def work(value, manager):
    with manager:
        return value
    unreachable = value
''')
    assert not any(node.name == "unreachable" for _, node in graph.nodes())


def test_receiver_field_write_read_and_return_preserve_local_dependency_chain():
    _, flows = extract('''def work(self, source):
    self.value = source
    copied = self.value
    return copied
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("source", "self.value"), ("self.value", "copied"), ("copied", "return_value")}


def test_nested_receiver_paths_and_augmented_fields_are_recognized():
    _, flows = extract('''def work(cls, source, delta):
    cls.inner.value = source
    cls.inner.value += delta
    return cls.inner.value
''')
    dependencies = {(edge.source_name, edge.target_name) for edge in flows}
    assert dependencies >= {("source", "cls.inner.value"), ("delta", "cls.inner.value"),
                            ("cls.inner.value", "return_value")}


def test_field_identity_is_not_guessed_for_computed_or_external_receivers():
    graph, _ = extract('''def work(source, other):
    make().value = source
    other.value = source
''')
    assert not any(node.name.endswith(".value") for _, node in graph.nodes())


def test_global_and_nonlocal_writes_do_not_create_owner_local_variables():
    for declaration in ("global shared", "nonlocal shared"):
        graph, flows = extract(f"def work(source):\n    {declaration}\n    shared = source\n    return shared\n")
        assert not any(node.name == "shared" for _, node in graph.nodes())
        assert not any(edge.source_name == "shared" or edge.target_name == "shared" for edge in flows)


def test_nested_scope_declarations_do_not_change_the_parent_binding():
    _, flows = extract('''def work(source):
    shared = source
    def nested():
        global shared
        shared = 42
    return shared
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("source", "shared"), ("shared", "return_value")}


def test_external_chained_assignment_still_records_its_local_target():
    graph, flows = extract('''def work(source):
    global shared
    shared = local = source
    return local
''')
    assert not any(node.name == "shared" for _, node in graph.nodes())
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("source", "local"), ("local", "return_value")}


def test_native_adapter_uses_shared_python_semantics_even_when_native_is_available(monkeypatch):
    from graphician._extract import python as adapter

    monkeypatch.setattr(adapter, "HAS_RUST", True)

    def old_native(*args, **kwargs):
        raise AssertionError("Python flow must not use the old native heuristic")

    monkeypatch.setattr(adapter, "_rust_extract_data_flow", old_native, raising=False)
    graph = Graph()
    owner = graph.add_node(Node.new(NodeKind.FUNCTION, "file::app.py::work"))
    count = adapter.extract_data_flow(
        graph, owner, "def work(source):\n    value = source\n    return value\n", source_path="app.py")
    assert count > 0
    parameter = graph.find_by_qname("param::file::app.py::work::source")
    local = graph.find_by_qname("var::file::app.py::work::value")
    returned = graph.find_by_qname("return::file::app.py::work")
    assert any(target == local for target, _ in graph.out_neighbors(parameter))
    assert any(target == returned for target, _ in graph.out_neighbors(local))


def test_for_loop_target_carries_iterable_dependency_into_body():
    _, flows = extract('''def work(values):
    for item in values:
        result = item
    return result
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("values", "item"), ("item", "result"), ("result", "return_value")}


def test_async_for_unpacking_binds_each_target_to_the_iterable():
    _, flows = extract('''async def work(values):
    async for key, value in values:
        copied = value
    return copied
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("values", "key"), ("values", "value"), ("value", "copied")}


def test_zero_iteration_loop_else_can_read_original_parameter():
    _, flows = extract('''def work(value, values):
    for value in values:
        pass
    else:
        copied = value
    return copied
''')
    assert {edge.source_kind for edge in flows
            if edge.source_name == "value" and edge.target_name == "copied"} == {"param", "variable"}


def test_loop_literal_iterable_is_not_treated_as_positional_assignment():
    _, flows = extract('''def work(first, second):
    for left, right in [first, second]:
        pass
''')
    for target in ("left", "right"):
        assert {edge.source_name for edge in flows if edge.target_name == target
                and edge.source_kind == "param"} == {"first", "second"}


def test_eager_comprehension_reads_iterable_filter_and_free_body_names():
    _, flows = extract('''def work(values, offset, predicate, item):
    result = [item + offset for item in values if predicate(item)]
    return result
''')
    assert {edge.source_name for edge in flows if edge.target_name == "result"
            and edge.source_kind == "param"} == {"values", "offset", "predicate"}


def test_nested_and_unpacking_comprehension_bindings_do_not_leak_outer_parameters():
    _, flows = extract('''def work(pairs, key, value):
    result = {key: [item for item in value] for key, value in pairs}
    return result
''')
    assert {edge.source_name for edge in flows if edge.target_name == "result"
            and edge.source_kind == "param"} == {"pairs"}


def test_comprehension_outer_iterable_reads_the_binding_before_shadowing():
    _, flows = extract("def work(value):\n    result = {value for value in value}\n")
    assert any(edge.source_name == "value" and edge.target_name == "result" for edge in flows)


def test_generator_creation_reads_only_its_immediate_outer_iterable():
    _, flows = extract('''def work(values, offset, item):
    result = (item + offset for item in values if offset)
''')
    assert {edge.source_name for edge in flows if edge.target_name == "result"
            and edge.source_kind == "param"} == {"values"}


def test_comprehension_receiver_shadowing_does_not_read_outer_self_fields():
    _, flows = extract('''def work(self, values):
    result = [self.value for self in values]
''')
    assert {edge.source_name for edge in flows if edge.target_name == "result"
            and edge.source_kind == "param"} == {"values"}


def test_later_comprehension_targets_are_local_even_before_their_clause():
    # Reading `later` before its target clause is an unbound comprehension
    # local, rather than a read of the enclosing parameter.
    _, flows = extract('''def work(values, others, later):
    result = [item for item in values if later for later in others]
''')
    assert {edge.source_name for edge in flows if edge.target_name == "result"
            and edge.source_kind == "param"} == {"values", "others"}


def test_context_manager_alias_carries_input_to_body_and_return():
    _, flows = extract('''def work(manager):
    with manager as resource:
        copied = resource
    return copied
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("manager", "resource"), ("resource", "copied"), ("copied", "return_value")}


def test_context_managers_bind_left_to_right_and_support_unpacking():
    _, flows = extract('''def work(first, second):
    with first() as resource, second(resource) as (left, right):
        copied = right
    return copied
''')
    assert {(edge.source_name, edge.target_name) for edge in flows} >= {
        ("first", "resource"), ("resource", "left"), ("resource", "right"), ("right", "copied")}


def test_async_context_binding_replaces_parameter_inside_body():
    _, flows = extract('''async def work(manager, resource):
    async with manager as resource:
        return resource
''')
    assert any(edge.source_name == "manager" and edge.target_name == "resource" for edge in flows)
    assert {edge.source_kind for edge in flows
            if edge.source_name == "resource" and edge.target_name == "return_value"} == {"variable"}


def test_simple_loop_closes_dependency_between_distinct_iteration_paths():
    graph, flows = extract('''def work(source, flags):
    for flag in flags:
        if flag:
            carried = source
        else:
            copied = carried
    return copied
''')
    assert any(edge.source_name == "carried" and edge.target_name == "copied" for edge in flows)
    owner = graph.node(graph.find_by_qname("file::app.py::work"))
    assert "loop_fixed_point" not in owner.properties["data_flow_analysis"]["construct_limits"]


def test_simple_while_loop_closes_loop_carried_dependencies():
    _, flows = extract('''def work(source, flag, other):
    while flag:
        if other:
            carried = source
        else:
            copied = carried
    return copied
''')
    assert any(edge.source_name == "carried" and edge.target_name == "copied" for edge in flows)


def test_loop_with_return_does_not_invent_cross_iteration_paths():
    graph, flows = extract('''def work(source, flags):
    for flag in flags:
        if flag:
            carried = source
        else:
            copied = carried
        return 0
    return 0
''')
    assert not any(edge.source_name == "carried" and edge.target_name == "copied" for edge in flows)
    owner = graph.node(graph.find_by_qname("file::app.py::work"))
    assert "loop_fixed_point" in owner.properties["data_flow_analysis"]["construct_limits"]


def test_loop_else_assignment_is_not_carried_back_into_loop_body():
    _, flows = extract('''def work(carried, source, flags):
    copied = 0
    for flag in flags:
        copied = carried
    else:
        carried = source
    return copied
''')
    assert not any(edge.source_name == "carried" and edge.source_kind == "variable"
                   and edge.target_name == "copied" for edge in flows)
