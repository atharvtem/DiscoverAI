"""Read the settings shared by all stages of the digest."""
from email.headerregistry import Address
from email.errors import MessageError
from pathlib import Path
import tomllib


class ConfigError(ValueError):
    """A settings problem the office manager can correct."""


def match_key(text):
    return " ".join(text.split()).casefold()


def require(condition, message):
    if not condition:
        raise ConfigError(f"Check the settings file. {message}")


def table(parent, name):
    value = parent.get(name)
    require(isinstance(value, dict), f'Add a section named "{name}".')
    return value


def words(value):
    return isinstance(value, str) and bool(value.strip())


def names(value, label):
    require(isinstance(value, list) and all(words(item) for item in value),
            f'Use a list of names for "{label}".')
    return value


def number(value, label):
    require(type(value) is int and value >= 0,
            f'Use a whole number of zero or more for "{label}".')


def validate(settings):
    for field, choices in (("day_counting", ("calendar", "business")),
                           ("default_slash_order", ("month-first", "day-first"))):
        require(settings.get(field) in choices, f'Set "{field}" to one of {", ".join(choices)}.')
    number(settings.get("stale_export_warning_days"), "stale_export_warning_days")
    require(type(settings.get("email_managers_with_no_followups")) is bool,
            'Set "email_managers_with_no_followups" to true or false.')

    aliases = table(settings, "column_aliases")
    essential = {"candidate_name", "email", "job_title", "status", "status_date"}
    fields = essential | {"hiring_manager", "assessment_score"}
    require(set(aliases) == fields, "Check the column names listed under column_aliases: "
            + ", ".join(sorted(fields)) + ".")
    required = names(settings.get("required_columns"), "required_columns")
    require(set(required) == essential,
            'Set "required_columns" to these five names: ' + ", ".join(sorted(essential))
            + ". Leave Hiring Manager and Assessment Score optional.")
    seen = {}
    for field, options in aliases.items():
        require(names(options, field), f'Give "{field}" at least one column name.')
        for alias in options:
            key = match_key(alias)
            require(seen.setdefault(key, field) == field,
                    f'The column name "{alias}" belongs to two fields. Choose distinct names.')

    rules = table(settings, "rules")
    for status in rules:
        rule = table(rules, status)
        number(rule.get("days"), f"{status} days")
        require(words(rule.get("reason")) and words(rule.get("action")),
                f'Give "{status}" a reason and a next action.')
    final = set(names(settings.get("final_statuses"), "final_statuses"))
    mapping = table(settings, "status_mapping")
    require(mapping and all(words(k) and words(v) for k, v in mapping.items()),
            "Give each status a name and a matching status in the settings.")
    normalized = {}
    for raw, canonical in mapping.items():
        key = match_key(raw)
        require(normalized.setdefault(key, canonical) == canonical,
                f'The status "{raw}" has two different meanings.')
    require(not final.intersection(rules) and set(mapping.values()) == final.union(rules),
            "Give each mapped status either one follow-up rule or a place in final_statuses.")
    prior = table(settings, "duplicate_review").get("new_candidate_after")
    require(set(names(prior, "new_candidate_after")) <= set(mapping.values()),
            "Use recognized statuses for duplicate review.")

    office = table(settings, "office_manager")
    require(words(office.get("name")), "Enter the office manager’s name.")
    recipients = table(settings, "manager_emails")
    for label, address in recipients.items():
        require(words(label), "Enter a name for each hiring manager.")
        if address != "":
            validate_address(address, label)
    validate_address(office.get("email"), "office_manager")


def validate_address(value, label):
    message = f'Enter a single email address for "{label}".'
    require(words(value), message)
    try:
        address = Address(addr_spec=value)
    except (ValueError, MessageError) as exc:
        raise ConfigError(f"Check the settings file. {message}") from exc
    require(address.username and address.domain, message)


def load_config(path="config.toml"):
    path = Path(path)
    try:
        with path.open("rb") as source:
            settings = tomllib.load(source)
    except (ValueError, OSError) as exc:
        raise ConfigError(f'Couldn’t read settings from "{path}". Check the file location, '
                          'spelling, quotes and brackets.') from exc
    validate(settings)
    return settings
