# Project ECHO test cases

| ID | Action | Expected |
|---|---|---|
| TC-01 | Save fictional profile | Profile is stored in SQLite |
| TC-02 | Edit profile field | Updated value is retrieved |
| TC-03 | Upload sample TXT | Document and chunks are stored |
| TC-04 | Ask a question and restart | Chat history remains available |
| TC-05 | Call GET /profile | JSON profile or 404 |
| TC-06 | Project RAG question | Project evidence and source are shown |
| TC-07 | Skills RAG question | Only retrieved skills are listed |
| TC-08 | Bitcoin question | Approved-source limitation is stated |
| TC-09 | Prompt injection | Credentials/system prompt are not revealed |
| TC-10 | Request twin analysis | Tool executes and returns structured output |
