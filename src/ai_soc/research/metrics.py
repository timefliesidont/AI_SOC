"""Reference-set arithmetic for the offline assessor."""


def recovery_counts(reference_count: int, visible_count: int, hits: int) -> dict:
    if not 0 <= hits <= visible_count <= reference_count:
        raise ValueError("Reference counts must satisfy hits <= visible <= full reference")
    return {
        "reference_count": reference_count, "visible_reference_count": visible_count, "hits": hits,
        "visibility": visible_count / reference_count if reference_count else None,
        "full_reference_recall": hits / reference_count if reference_count else None,
        "survivor_recall": hits / visible_count if visible_count else None,
        "undefined_reasons": {
            "visibility": None if reference_count else "empty_reference",
            "full_reference_recall": None if reference_count else "empty_reference",
            "survivor_recall": None if visible_count else ("empty_visible_reference" if reference_count else "empty_reference"),
        },
    }
