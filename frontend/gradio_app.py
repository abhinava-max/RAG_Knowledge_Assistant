import gradio as gr
from api_client import upload_document, ask_question, get_logs


def upload_ui(file):
    if file is None:
        return "Please choose a file."

    result = upload_document(file)

    return (
        f"Message: {result.get('message')}\n"
        f"Document ID: {result.get('document_id')}\n"
        f"Document Name: {result.get('document_name')}\n"
        f"Chunks Created: {result.get('chunks_created')}\n"
        f"Status: {result.get('status')}"
    )


def ask_ui(question):
    if not question or not question.strip():
        return "Please enter a question.", []

    result = ask_question(question)

    answer = result.get("answer", "No answer returned.")
    sources = result.get("sources", [])

    source_rows = []
    for i, src in enumerate(sources, 1):
        source_rows.append([
            i,
            src.get("document_name", ""),
            src.get("chunk_index", ""),
            src.get("relevance_score", ""),
            src.get("chunk_preview", ""),
        ])

    return answer, source_rows


def logs_ui():
    result = get_logs()
    logs = result.get("logs", [])

    rows = []
    for log in logs:
        rows.append([
            log.get("timestamp", ""),
            log.get("question", ""),
            log.get("answer", ""),
            log.get("confidence_level", ""),
            log.get("chunks_retrieved", 0),
        ])

    return rows


with gr.Blocks(title="AI Knowledge Assistant") as demo:
    gr.Markdown("# AI Knowledge Assistant")

    with gr.Tab("Upload"):
        file_input = gr.File(label="Upload document")
        upload_btn = gr.Button("Upload")
        upload_output = gr.Textbox(label="Status", lines=6)
        upload_btn.click(upload_ui, inputs=file_input, outputs=upload_output)

    with gr.Tab("Ask"):
        question_input = gr.Textbox(label="Ask a question", lines=3)
        ask_btn = gr.Button("Ask")
        answer_output = gr.Markdown(label="Answer")
        sources_output = gr.Dataframe(
            headers=["#", "Document", "Chunk", "Relevance", "Preview"],
            label="Sources",
            wrap=True,
        )
        ask_btn.click(
            ask_ui,
            inputs=question_input,
            outputs=[answer_output, sources_output],
        )

    with gr.Tab("Logs"):
        refresh_btn = gr.Button("Refresh Logs")
        logs_output = gr.Dataframe(
            headers=["Timestamp", "Question", "Answer", "Confidence", "Chunks"],
            label="Query Logs",
            wrap=True,
        )
        refresh_btn.click(logs_ui, outputs=logs_output)

demo.launch(share=True)