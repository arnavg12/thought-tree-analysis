import ast
import copy

'''
Code Limitations:
currently do statement not expression level inlining 
f(f(x)) will not work for instance and neither will return f(x) + 1
to fix this would require recursive inlining and multiple passes
'''

def find_local_vars(node):
    vars_set = set()
    for n in ast.walk(node): # iterate through all objs in node
        if isinstance(n, ast.arg): # we must rename function arguments
            vars_set.add(n.arg)
        elif isinstance(n, ast.Assign): # we must rename args in assignments
            for t in n.targets:
                if isinstance(t, ast.Name):
                    vars_set.add(t.id)
        elif isinstance(n, ast.For): # we must rename args in loops
            if isinstance(n.target, ast.Name):
                vars_set.add(n.target.id)
    return vars_set

def get_fn(tree, name):
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None

# Recursively add prefix to local variables in AST node.
def rename_fn(node, mapping):
    # base cases
    if isinstance(node, ast.Name):
        if node.id in mapping:
            return ast.copy_location(ast.Name(id=mapping[node.id], ctx=node.ctx), node)
        return node

    if isinstance(node, ast.arg):
        if node.arg in mapping:
            return ast.arg(arg=mapping[node.arg])
        return node
    
    # recursive cases
    for field, value in ast.iter_fields(node):
        if isinstance(value, list):
            new_list = []
            for item in value:
                if isinstance(item, ast.AST):
                    new_list.append(rename_fn(item, mapping))
                else:
                    new_list.append(item)
            setattr(node, field, new_list)
        elif isinstance(value, ast.AST):
            setattr(node, field, rename_fn(value, mapping))
    return node

def is_fn_call(call):
    return isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "f"

def inline_helper(f_arg, f_body, f_ret, f_param, mapping):
    body = [rename_fn(copy.deepcopy(stmt), mapping) for stmt in f_body]
    ret = rename_fn(copy.deepcopy(f_ret), mapping)

    init = ast.Assign(
        targets=[ast.Name(id=f_param, ctx=ast.Store())],
        value=copy.deepcopy(f_arg)
    )
    return [init] + body, ret

def inline_f_into_g(f, g):
    f_tree = ast.parse(f)
    g_tree = ast.parse(g)
    f_fn = get_fn(f_tree, "f")
    g_fn = get_fn(g_tree, "g")
    
    params = [arg.arg for arg in f_fn.args.args]
    local_vars = find_local_vars(f_fn)
    mapping = {}
    for p in params:
        mapping[p] = "f_" + p
    for v in local_vars:
        if v not in mapping:
            mapping[v] = "f_" + v
    f_param = mapping[params[0]]
    
    f_body = [copy.deepcopy(s) for s in f_fn.body[:-1]]
    f_ret = copy.deepcopy(f_fn.body[-1].value)
    
    new_body = []
    for stmt in g_fn.body:
        # only support statement level inlining for now
        # expression level would require several compilation passes
        # case 1: assignment
        if (isinstance(stmt, ast.Assign) and is_fn_call(stmt.value)):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param, mapping)
            new_body.extend(body)
            new_body.append(ast.Assign(targets = stmt.targets, value = ret))
        # case 2: expression
        elif (isinstance(stmt, ast.Expr)) and is_fn_call(stmt.value):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param, mapping)
            new_body.extend(body)
            new_body.append(ast.Expr(value = ret))
        # case 3: return
        elif (isinstance(stmt, ast.Return)) and is_fn_call(stmt.value):
            arg = stmt.value.args[0]
            body, ret = inline_helper(arg, f_body, f_ret, f_param, mapping)
            new_body.extend(body)
            new_body.append(ast.Return(value = ret))
            
        else:
            new_body.append(stmt)
    g_fn.body = new_body
    ast.fix_missing_locations(g_tree) 
    return ast.unparse(g_tree)
