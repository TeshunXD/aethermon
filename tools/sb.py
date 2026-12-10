"""Small toolkit for reading and writing Scratch 3 project.json block graphs.

Expressions are plain Python values:
    5 / 2.5            -> number literal        'text'      -> text literal
    V('PlX')           -> variable reporter     Op(...)     -> any reporter/boolean block
Statements are created with Script.stmt(...) and chained with Script.seq([...]).
"""
import itertools
import json
import zipfile

_ids = itertools.count(1)


def new_id(taken):
    while True:
        i = 'ae' + format(next(_ids), '06x')
        if i not in taken:
            return i


class V:
    """Variable reporter by name; local=True means a variable owned by the sprite being edited (one per clone)."""
    def __init__(self, name, local=False):
        self.name = name
        self.local = local


class Op:
    """Reporter or boolean block: opcode plus named inputs/fields."""
    def __init__(self, opcode, fields=None, shadow_menu=None, **inputs):
        self.opcode = opcode
        self.fields = fields or {}
        self.inputs = inputs
        self.shadow_menu = shadow_menu


class Project:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        self.data = json.loads(self.zip.read('project.json'))
        self.stage = self.data['targets'][0]

    def target(self, name):
        return next(t for t in self.data['targets'] if t['name'] == name)

    def has_target(self, name):
        return any(t['name'] == name for t in self.data['targets'])

    def var_id(self, name, create=True):
        for vid, (vname, _value) in self.stage['variables'].items():
            if vname == name:
                return vid
        if not create:
            raise KeyError(name)
        vid = new_id(self.stage['variables'])
        self.stage['variables'][vid] = [name, 0]
        return vid

    def broadcast_id(self, name):
        for bid, bname in self.stage['broadcasts'].items():
            if bname == name:
                return bid
        bid = new_id(self.stage['broadcasts'])
        self.stage['broadcasts'][bid] = name
        return bid


class Script:
    """Builds blocks into one target's block dict."""
    def __init__(self, project, target):
        self.p = project
        self.t = target
        self.B = target['blocks']

    # ---------------------------------------------------------------- creation
    def _add(self, opcode, inputs=None, fields=None, shadow=False, top=False, mutation=None):
        bid = new_id(self.B)
        self.B[bid] = {'opcode': opcode, 'next': None, 'parent': None, 'inputs': inputs or {}, 'fields': fields or {},
                       'shadow': shadow, 'topLevel': top}
        if top:
            self.B[bid]['x'] = 0
            self.B[bid]['y'] = 0
        if mutation:
            self.B[bid]['mutation'] = mutation
        return bid

    def _input(self, parent, value, boolean=False):
        """Encode a Python value as a Scratch input array."""
        if isinstance(value, bool):
            raise TypeError('use a boolean block, not a Python bool')
        if isinstance(value, (int, float)):
            return [1, [4, str(value)]]
        if isinstance(value, str) and value not in self.B:
            return [1, [10, value]]
        if isinstance(value, V):
            return [3, [12, value.name, self.local_var_id(value.name) if value.local else self.p.var_id(value.name)], [10, '']]
        bid = value if isinstance(value, str) else self.expr(value)
        self.B[bid]['parent'] = parent
        if self.B[bid].get('shadow'):
            return [1, bid]
        return [2, bid] if boolean else [3, bid, [10, '']]

    def local_var_id(self, name):
        for vid, (vname, _value) in self.t['variables'].items():
            if vname == name:
                return vid
        vid = new_id(self.t['variables'])
        self.t['variables'][vid] = [name, 0]
        return vid

    def menu(self, opcode, field, value):
        """A dropdown shadow block (costume menu, clone menu, sensing 'of' object menu...)."""
        return self._add(opcode, fields={field: [value, None]}, shadow=True)

    def expr(self, op):
        bid = self._add(op.opcode, fields={k: [v, None] for k, v in op.fields.items()})
        logical = op.opcode in ('operator_and', 'operator_or', 'operator_not')
        for k, v in op.inputs.items():
            self.B[bid]['inputs'][k] = self._input(bid, v, boolean=logical and k.startswith('OPERAND'))
        return bid

    def stmt(self, opcode, fields=None, **inputs):
        bid = self._add(opcode, fields={k: (v if isinstance(v, list) else [v, None]) for k, v in (fields or {}).items()})
        for k, v in inputs.items():
            self.B[bid]['inputs'][k] = self._input(bid, v, boolean=k == 'CONDITION')
        return bid

    def seq(self, ids):
        ids = [i for i in ids if i]
        for a, b in zip(ids, ids[1:]):
            self.B[a]['next'] = b
            self.B[b]['parent'] = a
        return ids[0] if ids else None

    def substack(self, parent, key, body):
        first = self.seq(body)
        if first:
            self.B[parent]['inputs'][key] = [2, first]
            self.B[first]['parent'] = parent

    # ---------------------------------------------------------------- statement helpers
    def set_var(self, name, value, local=False):
        vid = self.local_var_id(name) if local else self.p.var_id(name)
        return self.stmt('data_setvariableto', fields={'VARIABLE': [name, vid]}, VALUE=value)

    def change_var(self, name, value, local=False):
        vid = self.local_var_id(name) if local else self.p.var_id(name)
        return self.stmt('data_changevariableby', fields={'VARIABLE': [name, vid]}, VALUE=value)

    def repeat(self, times, body):
        bid = self.stmt('control_repeat', TIMES=times)
        self.substack(bid, 'SUBSTACK', body)
        return bid

    def hat_clone(self, body, x=0, y=0):
        hat = self._add('control_start_as_clone', top=True)
        self.B[hat].update(x=x, y=y)
        self.B[hat]['next'] = self.seq(body)
        self.B[self.B[hat]['next']]['parent'] = hat
        return hat

    def broadcast(self, name, wait=False):
        menu = self._add('event_broadcast_menu', fields={'BROADCAST_OPTION': [name, self.p.broadcast_id(name)]}, shadow=True)
        bid = self._add('event_broadcastandwait' if wait else 'event_broadcast')
        self.B[bid]['inputs']['BROADCAST_INPUT'] = [1, menu]
        self.B[menu]['parent'] = bid
        return bid

    def forever(self, body):
        bid = self._add('control_forever')
        self.substack(bid, 'SUBSTACK', body)
        return bid

    def if_(self, cond, body, else_body=None):
        bid = self.stmt('control_if_else' if else_body else 'control_if', CONDITION=cond)
        self.substack(bid, 'SUBSTACK', body)
        if else_body:
            self.substack(bid, 'SUBSTACK2', else_body)
        return bid

    def wait(self, seconds):
        return self.stmt('control_wait', DURATION=seconds)

    def hide(self):
        return self.stmt('looks_hide')

    def hat_flag(self, body, x=0, y=0):
        hat = self._add('event_whenflagclicked', top=True)
        self.B[hat].update(x=x, y=y)
        self.B[hat]['next'] = self.seq(body)
        self.B[self.B[hat]['next']]['parent'] = hat
        return hat

    def hat_receive(self, name, body, x=0, y=0):
        hat = self._add('event_whenbroadcastreceived', fields={'BROADCAST_OPTION': [name, self.p.broadcast_id(name)]}, top=True)
        self.B[hat].update(x=x, y=y)
        self.B[hat]['next'] = self.seq(body)
        self.B[self.B[hat]['next']]['parent'] = hat
        return hat

    # ---------------------------------------------------------------- editing existing graphs
    def delete_tree(self, bid, follow_next=False):
        """Delete a block, everything plugged into it and (optionally) the rest of its stack."""
        stack = [(bid, follow_next)]
        while stack:
            cur, with_next = stack.pop()
            b = self.B.pop(cur, None)
            if not isinstance(b, dict):
                continue
            for v in b['inputs'].values():
                for x in v[1:]:
                    if isinstance(x, str) and x in self.B:
                        stack.append((x, True))      # substacks and nested reporters own their whole chain
            if with_next and b.get('next'):
                stack.append((b['next'], True))

    def unlink(self, bid):
        """Remove one statement from its stack, joining its neighbours, and delete it."""
        b = self.B[bid]
        parent, nxt = b.get('parent'), b.get('next')
        if parent:
            pb = self.B[parent]
            if pb.get('next') == bid:
                pb['next'] = nxt
            else:
                for k, v in pb['inputs'].items():
                    if len(v) > 1 and v[1] == bid:
                        if nxt:
                            pb['inputs'][k] = [2, nxt]
                        else:
                            del pb['inputs'][k]
                        break
        if nxt:
            self.B[nxt]['parent'] = parent
            if not parent:
                self.B[nxt]['topLevel'] = True
                self.B[nxt]['x'], self.B[nxt]['y'] = b.get('x', 0), b.get('y', 0)
        b['next'] = None
        self.delete_tree(bid)

    def replace(self, old, new):
        """Put statement `new` (a single block or a chain) where statement `old` was, then delete `old`."""
        b = self.B[old]
        parent, nxt = b.get('parent'), b.get('next')
        last = new
        while self.B[last].get('next'):
            last = self.B[last]['next']
        self.B[new]['parent'] = parent
        if parent:
            pb = self.B[parent]
            if pb.get('next') == old:
                pb['next'] = new
            else:
                for k, v in pb['inputs'].items():
                    if len(v) > 1 and v[1] == old:
                        pb['inputs'][k] = [2, new]
                        break
        self.B[last]['next'] = nxt
        if nxt:
            self.B[nxt]['parent'] = last
        b['next'] = None
        self.delete_tree(old)

    def set_input(self, bid, key, value, boolean=False):
        old = self.B[bid]['inputs'].get(key)
        if old:
            for x in old[1:]:
                if isinstance(x, str) and x in self.B and not self.B[x].get('shadow'):
                    self.delete_tree(x)
                elif isinstance(x, str) and x in self.B:
                    self.delete_tree(x)
        self.B[bid]['inputs'][key] = self._input(bid, value, boolean=boolean)

    def top_of(self, bid):
        while self.B[bid].get('parent'):
            bid = self.B[bid]['parent']
        return bid

    def proc_body(self, proccode_prefix):
        for bid, b in self.B.items():
            if isinstance(b, dict) and b['opcode'] == 'procedures_definition':
                code = self.B[b['inputs']['custom_block'][1]]['mutation']['proccode']
                if code.startswith(proccode_prefix):
                    return bid
        raise KeyError(proccode_prefix)


def check_integrity(project):
    """Every reference must resolve, and parent/next links must agree. Returns a list of problems."""
    problems = []
    for t in project.data['targets']:
        B = t['blocks']
        for bid, b in B.items():
            if not isinstance(b, dict):
                continue
            if b.get('next') and (b['next'] not in B or B[b['next']].get('parent') != bid):
                problems.append((t['name'], bid, 'bad next link'))
            if b.get('parent') and b['parent'] not in B:
                problems.append((t['name'], bid, 'missing parent'))
            if not b.get('parent') and not b.get('topLevel'):
                problems.append((t['name'], bid, 'orphan ' + b['opcode']))
            for k, v in b['inputs'].items():
                if not isinstance(v, list) or len(v) < 2 or v[0] not in (1, 2, 3):
                    problems.append((t['name'], bid, f'bad input {k}'))
                    continue
                for x in v[1:]:
                    if isinstance(x, str) and (x not in B or B[x].get('parent') != bid):
                        problems.append((t['name'], bid, f'dangling input {k}'))
    return problems
