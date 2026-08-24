"""
Configuration mapping logical fields to the actual Kaggle dataset (tedlozzo/apaches-jira-issues) columns.
"""

SCHEMA = {
    "issues": {
        "issue_id": "key",
        "created_at": "created",
        "resolved_at": "resolutiondate",
        "status": "status.name",
        "priority": "priority.name",
        "assignee": "assignee"
    },
    "changelog": {
        "issue_id": "key",
        "timestamp": "created",
        "field_changed": "field",
        "from_value": "fromString",
        "to_value": "toString"
    },
    "comments": {
        "issue_id": "key",
        "timestamp": "comment.created",
        "author": "comment.author",
        "body": "comment.body"
    },
    "links": {
        "timestamp": None  # Dataset does not contain a timestamp for links
    }
}
