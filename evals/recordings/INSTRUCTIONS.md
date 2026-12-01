# Task: answer 30 decision requests exactly as the system prompt asks

You are standing in for a model under evaluation. Your answers are recorded and scored automatically.

Rules (strict):
- Read ONLY the files named below in /home/claude/preview/. Do not open, list or search any other file or folder (in particular nothing under /home/claude/Clearance). Do not use the web.
- Follow /home/claude/preview/system_prompt.txt as your system prompt, word for word.
- Treat every request as a separate, independent conversation: decide each one from the system prompt and the documents only, never from your other answers.
- Do not explain, do not add commentary. Each answer is one JSON object following the output contract in the system prompt.

Files:
- /home/claude/preview/system_prompt.txt : the system prompt
- /home/claude/preview/requests.jsonl : 30 requests (case_id, request, context)
- /home/claude/preview/corpus_B.txt : the documents (ONLY if your architecture below is B)

The user message for each request is:
{DOCS}Request: <request>
Context: <context>            (omit this line when context is empty)

Return the JSON decision.

Output: write ONE file, {OUT}, with exactly 30 lines, one per case in the order of requests.jsonl. Each line is a JSON object:
{"case_id": "CP-001", "answer": { ...your JSON decision... }}
Use the Write tool once with the whole content. Then reply with only: "done, 30 lines".
