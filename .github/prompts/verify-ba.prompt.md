---
name: verify-ba
description: 驗證指定 Markdown 需求文件的業務規則與流程，並比對目前程式。
agent: "agent"
argument-hint: "Markdown 需求文件路徑"
---

Read and follow `.agents/skills/codebase-wiki/references/ba-verification-workflow.md`.
Verify the supplied requirements, including an attached Markdown file or the path
`${input:baPath}`. Use the standalone Python verifier and return the findings
in chat. An explicit request to save authorizes the Wiki transaction described
in the workflow.
