# Curated Open-source Reference Library

This library is a small set of **link-based learning references**, not application code. It supports original implementation of the SWE301 SA3 Marathon Race Entry and Kit Collection Booking System without changing the Flask + Jinja + SQLite + pytest stack.

## How to use it

1. Read the guide for your assigned area before coding.
2. Open only the pinned source links relevant to the next small task.
3. Explain the pattern in your own words, then design and write original Python, templates, schema and pytest tests.
4. Record the requirement, branch, tests and review evidence in the existing project documents.

Do not copy reference routes, schemas, tests, configuration, dependencies or credentials into `app/`. The only approved use is learning from the described patterns. The directory [`third-party/`](third-party/README.md) intentionally contains no third-party source files.

## Contents

| Audience | Guide | Focus |
| --- | --- | --- |
| Hu Rui（胡瑞） | [Authentication](auth/README.md) | Registration, login, logout, sessions and authorization |
| Jin Shihao（金世皓） | [Race entry](race-entry/README.md) | Race/category selection, duplicate entries and forms |
| Jin Shihao（金世皓） and Yan Nachuan（严纳川） | [Booking](booking/README.md) | Kit slots, capacity transaction, integrity and tests |
| Everyone | [Source attribution](SOURCE_ATTRIBUTION.md) | Licence status, pinned sources, restrictions and security review |

## Library decision

No source is copied, even where an MIT licence would allow it. This is the smallest and safest approach for academic integrity: each developer's code and tests remain clearly original, the executable application gets no third-party dependency or implementation, and the team avoids inheriting flaws in the examples. See the completed [open-source review](../research/Open_Source_Reference_Review.md) for the full technical comparison.

