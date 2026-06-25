import ast
import copy

'''
Code Limitations:
currently do statement not expression level inlining 
f(f(x)) will not work for instance and neither will return f(x) + 1
to fix this would require recursive inlining and multiple passes
'''

def get_fn(tree, name):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None

# Recursively add prefix to local variables in AST node.
def prefix_fn(node, prefix):
    # base cases
    if isinstance(node, ast.Name):
        return ast.Name(id = prefix + node.id, ctx = node.ctx)
    # recursive cases
    for field, value in ast.iter_fields(node):
        if isinstance(value, list):
            new_list = []
            for item in value:
                if isinstance(item, ast.AST):
                    new_list.append(prefix_fn(item, prefix))
                else:
                    new_list.append(item)
            setattr(node, field, new_list)
        elif isinstance(value, ast.AST):
            setattr(node, field, prefix_fn(value, prefix))
    return node

# Recursively replace parameter in f with argument passed in by g.
def replace_fn(node, param, arg):
    if isinstance(node, ast.Name) and node.id == param:
        return copy.deepcopy(arg)
    for field, value in ast.iter_fields(node):
        if isinstance(value, list):
            new_list = []
            for item in value:
                if isinstance(item, ast.AST):
                    new_list.append(replace_fn(item, param, arg))
                else:
                    new_list.append(item)
            setattr(node, field, new_list)
        elif isinstance(value, ast.AST):
            setattr(node, field, replace_fn(value, param, arg))
    return node

def is_fn_call(call):
    return isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "f"

def inline_helper(f_arg, f_body, f_ret, f_param):
    body = [prefix_fn(copy.deepcopy(stmt), "f_") for stmt in f_body]
    ret = prefix_fn(copy.deepcopy(f_ret), "f_")

    body = [replace_fn(stmt, f_param, f_arg) for stmt in body]
    ret = replace_fn(ret, f_param, f_arg)

    return body, ret

def inline_f_into_g(f, g):
    f_tree = ast.parse(f)
    g_tree = ast.parse(g)
    f_fn = get_fn(f_tree, "f")
    g_fn = get_fn(g_tree, "g")
    # for now assume f takes a single parameter
    f_param = "f_" + f_fn.args.args[0].arg
    f_body, f_ret = f_fn.body[:-1], f_fn.body[-1].value
    new_body = []
    for stmt in g_fn.body:
        # only support statement level inlining for now
        # expression level would require several compilation passes
        # case 1: assignment
        if (isinstance(stmt, ast.Assign) and is_fn_call(stmt.value)):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param)
            new_body.extend(body)
            new_body.append(ast.Assign(targets = stmt.targets, value = ret))
        # case 2: expression
        elif (isinstance(stmt, ast.Expr)) and is_fn_call(stmt.value):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param)
            new_body.extend(body)
            new_body.append(ast.Expr(value = ret))
        # case 3: return
        elif (isinstance(stmt, ast.Return)) and is_fn_call(stmt.value):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param)
            new_body.extend(body)
            new_body.append(ast.Return(value = ret))
            
        else:
            new_body.append(stmt)
    g_fn.body = new_body
    ast.fix_missing_locations(g_tree) 
    return ast.unparse(g_tree)
