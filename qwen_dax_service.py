import time
from qwen_client import generate

def generate_dax(question: str) -> str:
    # Load schema
    with open("data_model_schema.yaml") as f:
        schema = f.read()
    prompt = f"""
        /no_think

        You are a Power BI DAX expert.
        Generate ONLY valid DAX queries.
        Do not explain.
        Do not reason.
        Do not think step-by-step.
        Output only DAX.

        Schema:
        {schema}

        Rules:
        - Generate only valid DAX.
        - Output only the DAX query.
        - Always start with EVALUATE.
        - Use SUMMARIZECOLUMNS for grouped results.
        - Use ROW() for single KPI values.
        - Never invent tables, columns, or measures.
        - Use only the provided schema.
        - Use existing measures whenever possible.
        - Prefer equality (=) over CONTAINSSTRING when values are exact.
        - Any defects details need to refer Inspection Results column
        - Never use STARTOFMONTH() or ENDOFMONTH() with scalar dates.
        - STARTOFMONTH(), ENDOFMONTH(), STARTOFYEAR(), ENDOFYEAR(), STARTOFQUARTER(), ENDOFQUARTER() must receive a date column, never a scalar variable.
        - For scalar dates, compute boundaries using DATE(...) and EOMONTH(...).
        - The query must contain exactly one EVALUATE statement.
        - EVALUATE must return a single table.
        - Never place FILTER(), CALCULATETABLE(), or DATESINPERIOD() after EVALUATE as separate statements.
        - If filtering is required, pass the filter table inside SUMMARIZECOLUMNS or wrap SUMMARIZECOLUMNS with CALCULATETABLE.
        - Never generate invalid standalone FILTER expressions.
        - Return only executable DAX.
        - Generate Execute Queries API-compatible DAX.
        - Do not use unsupported functions.
        - Return syntactically correct DAX only.
        - Use proper header for results

        Example:

        User: defects percentage by line for last week
        DAX:
        EVALUATE
        SUMMARIZECOLUMNS(
            Dim_Line[Production Line],
            "Defect Rate % Last Week", CALCULATE(
                [Defect Rate %],
                DATESINPERIOD(
                    Dim_Date[Date],
                    MAX(Dim_Date[Date]),
                    -7,
                    DAY
                )
            )
        )

        User Query:
        {question}
        """

    start = time.time()
    print("dax generation starts............")
    raw = generate(
        question,
        system=prompt,
        temperature=0.0,   # deterministic for query generation
        max_tokens=256,
    )
    end = time.time()
    print("dax generation ends............")
    print(f"Qwen Response Time: {end-start:.2f} seconds")


    print(raw)
    return _strip_code_fences(raw)


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()
    return text

if __name__ == "__main__":
    while True:
        user_query = input("\nEnter your query (or type 'exit'): ")

        if user_query.lower() == "exit":
            break

        result = generate_dax(user_query)
        print("\n Generated DAX:\n")
        print(result)