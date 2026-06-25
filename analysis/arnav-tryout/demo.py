from inline import inline_f_into_g

f = """
def f(x):
    y = x * x
    return y + 1
    """
g = """def g(x):
    y = f(x)
    return y
    """

print("original functions:")
print(f)
print(g)
print("f inlined into g:\n")
inlined_g = inline_f_into_g(f, g)
print(inlined_g + "\n")
ns = {}
exec(inlined_g, ns)
input = 3
output = ns["g"](input)
print(f"input: {input}, output: {output}")
