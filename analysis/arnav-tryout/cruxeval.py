import pandas as pd
import ast
import textwrap

# get data from public cruxeval dataset here:
# https://huggingface.co/datasets/cruxeval-org/cruxeval

df = pd.read_json("hf://datasets/cruxeval-org/cruxeval/test.jsonl", lines = True)

def safe_eval(s):
    try:
        return ast.literal_eval(s)
    except (ValueError, SyntaxError):
        return s
    
def run(problem, input = None):
    if input is None:
        input = problem.input_obj
    if isinstance(input, tuple):
        return problem.fn(*input)
    else:
        return problem.fn(input)

class Problem:
    def __init__(self, row):
        self.id = row['id']
        self.code = row['code']
        #print(self.code)
        self.input = row['input']
        self.output = row['output']
        self.input_obj = safe_eval(self.input)
        self.output_obj = safe_eval(self.output)
        ns = {}
        exec(textwrap.dedent(self.code), ns)
        self.fn = ns['f']
        
    def __str__(self):
        return (
            f"Problem(id = {self.id}, "
            f"input = {self.input}, output = {self.output})"
        )
        
# given an index return the corresponding cruxeval problem object
def getProblem(index):
    row = df.iloc[index]
    return Problem(row)

def compatible(f_problem, g_problem):
    try:
        g_out = run(g_problem)
        run(f_problem, g_out)
        return True
    except Exception:
        return False
    
def compose(f_problem, g_problem):
    g_out = run(g_problem)
    answer = run(f_problem, g_out)
    return {
        "f_id": f_problem.id,
        "g_id": g_problem.id,
        "f_code": f_problem.code,
        "g_code": g_problem.code,
        "input": repr(g_problem.input_obj),
        "output": repr(answer)
    }

def compose_if_possible(f_index, g_index):
    f_problem = getProblem(f_index)
    g_problem = getProblem(g_index)
    if compatible(f_problem, g_problem):
        return compose(f_problem, g_problem)
    else:
        return "cannot compose these functions"

f_index = int(input("Enter the index for f: "))
g_index = int(input("Enter the index for g: "))
result = compose_if_possible(f_index, g_index)
if isinstance(result, str):
    print(result)
else:
    print(f"\nf: {result['f_id']}")
    print(result["f_code"])

    print(f"\ng: {result['g_id']}")
    print(result["g_code"])

    print(f"\nInput: {result['input']}")
    print(f"Expected Output: {result['output']}")