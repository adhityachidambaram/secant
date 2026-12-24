"""Read an incident in a format nobody agreed on beforehand: any JSON, CSV, YAML, logs, a Git log or a repository, in one file, a folder or a zip.

  sources    opens files and hands out the records and lines in them
  meaning    says what a field is, whatever it is called
  recognise  says what each record is: an alert, a run, a change, a log line, a measurement
  assemble   writes the evidence folder that the engine reads, and lists what it had to assume and what it could not use

Nothing is guessed silently, and a field that looks like the answer to the incident is never read."""
from .assemble import NotAnIncident, read_any

__all__ = ["NotAnIncident", "read_any"]
