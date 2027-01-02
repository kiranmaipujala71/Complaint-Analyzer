import os

import gradio as gr

from service import run


def handle(text):
    try:
        ticket = run(text)
    except ValueError as error:
        return str(error), {}
    except Exception as error:
        print(error)
        return f"Error: {type(error).__name__}: {str(error)[:300]}", {}
    return ticket["reply"], ticket


demo = gr.Interface(
    fn=handle,
    inputs=gr.Textbox(lines=6, label="Customer complaint"),
    outputs=[gr.Textbox(label="Reply"), gr.JSON(label="Support ticket")],
    title="Complaint Analyzer",
    flagging_mode="never",
)

if __name__ == "__main__":
    port = os.getenv("PORT")  # set by the hosting service
    demo.launch(server_name="0.0.0.0" if port else "127.0.0.1",
                server_port=int(port or 7860),share=True)
