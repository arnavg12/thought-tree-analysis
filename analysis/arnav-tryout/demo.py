from inline import inline_f_into_g

f = """
def f(x):
    x = 1
    y = x * x * 2
    return y + 1
    """
g = """def g(x):
    x = 2
    y = f(x)
    z = x
    return z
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
