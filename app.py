
import os
import re
import ast
import gradio as gr
import matplotlib.pyplot as plt
import networkx as nx


def analyze(expression):
    try:
        if not expression.strip():
            return "Enter an expression.", "", "", None

        tokens = re.findall(r'\d+(?:\.\d+)?|[+\-*/()]', expression)

        if ''.join(tokens) != expression.replace(" ", ""):
            return "Invalid character or number.", "", "", None

        tree = ast.parse(expression, mode="eval")

        allowed = (
            ast.Expression, ast.Constant, ast.BinOp,
            ast.UnaryOp, ast.Add, ast.Sub, ast.Mult,
            ast.Div, ast.UAdd, ast.USub
        )

        for node in ast.walk(tree):
            if not isinstance(node, allowed):
                return "Invalid expression.", "", "", None
            if isinstance(node, ast.Constant) and (
                not isinstance(node.value, (int, float))
                or isinstance(node.value, bool)
            ):
                return "Only numbers are allowed.", "", "", None

        if any(isinstance(n, ast.Div) for n in ast.walk(tree)):
            pass

        def calculate(node):
            if isinstance(node, ast.Expression):
                return calculate(node.body)
            if isinstance(node, ast.Constant):
                return node.value
            if isinstance(node, ast.UnaryOp):
                value = calculate(node.operand)
                return value if isinstance(node.op, ast.UAdd) else -value
            if isinstance(node, ast.BinOp):
                a = calculate(node.left)
                b = calculate(node.right)
                if isinstance(node.op, ast.Add):
                    return a + b
                if isinstance(node.op, ast.Sub):
                    return a - b
                if isinstance(node.op, ast.Mult):
                    return a * b
                if isinstance(node.op, ast.Div):
                    if b == 0:
                        raise ZeroDivisionError
                    return a / b

        result = calculate(tree)

        graph = nx.DiGraph()

        def add_nodes(node, parent=None):
            label = type(node).__name__
            if isinstance(node, ast.Constant):
                label = str(node.value)
            elif isinstance(node, ast.operator):
                label = type(node).__name__

            current = str(id(node))
            graph.add_node(current, label=label)

            if parent:
                graph.add_edge(parent, current)

            for child in ast.iter_child_nodes(node):
                add_nodes(child, current)

        add_nodes(tree)

        positions = nx.spring_layout(graph, seed=10)
        labels = nx.get_node_attributes(graph, "label")

        fig, ax = plt.subplots(figsize=(7, 4))
        nx.draw(
            graph, positions, labels=labels,
            with_labels=True, node_size=1800,
            node_color="lightblue", font_size=9,
            arrows=True, ax=ax
        )
        ax.set_title("Abstract Syntax Tree")
        plt.tight_layout()

        return (
            str(tokens),
            "Syntax: Valid",
            f"Semantic: Valid\nResult: {result}",
            fig
        )

    except ZeroDivisionError:
        return str(tokens), "Syntax: Valid", "Error: Division by zero", None
    except Exception:
        return "", "Syntax: Invalid", "Invalid expression", None


demo = gr.Interface(
    fn=analyze,
    inputs=gr.Textbox(
        label="Enter Mathematical Expression",
        placeholder="(10 + 20) * 5"
    ),
    outputs=[
        gr.Textbox(label="Lexical Analysis"),
        gr.Textbox(label="Syntax Analysis"),
        gr.Textbox(label="Semantic Analysis & Result"),
        gr.Plot(label="AST Visualization")
    ],
    title="Mathematical Expression Analyzer",
    description="Lexical, Syntax and Semantic Analysis with AST Visualization"
)

if __name__ == "__main__":
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 10000))
    )
