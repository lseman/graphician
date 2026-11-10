"""Compatibility entry point for the Python extraction comparison."""

if __package__:
    from .compare_extraction_backends import compare, main, records
else:
    from compare_extraction_backends import compare, main, records  # noqa: F401

if __name__ == "__main__":
    main()
