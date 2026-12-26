import ast,collections
tree=ast.parse(open('mkdie.py').read())
scope={'routes':collections.Counter()}
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in ('cells','S','starts'):
        exec(compile(ast.Module(body=[node],type_ignores=[]),'mkdie.py','exec'),scope)
def run(f,mode,pairs):
    scope['FK']=f
    return list(scope['starts']({14:mode},pairs))
bounce=1<<252
assert run(True,1<<8,{2:bounce})==[]
assert run(True,1<<8,{2:bounce|8,3:bounce})==[(256,4,8),(256,8,bounce)]
assert run(False,2048|256,{0:1,1:4,2:8})==[(2048,1,1),(2048,2,4)]
assert run(True,2048|256,{0:1,1:4,2:8})==[(256,4,8)]
assert scope['routes']['continued-play']==2
print('Mixed mode, page, pure bounce and mixed bounce checks passed')
