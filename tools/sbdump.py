"""Pretty-print Scratch 3 scripts as readable pseudo-code. usage: sbdump.py <sb3> <sprite> [hat filter] [maxlines]"""
import json, sys, zipfile

def load(path):
    return json.loads(zipfile.ZipFile(path).read('project.json'))

def make_expr(B):
    def ex(x):
        if isinstance(x, list):
            if x[0] in (1, 2, 3):
                return ex(x[1]) if len(x) > 1 else '?'
            if x[0] in (12, 13):
                return ('$' if x[0] == 12 else '@') + x[1]
            if x[0] == 11:
                return '<' + x[1] + '>'
            return repr(x[1]) if len(x) > 1 else '?'
        if x is None:
            return '_'
        if isinstance(x, str) and x in B:
            b = B[x]
            op = b['opcode']
            if op == 'argument_reporter_string_number' or op == 'argument_reporter_boolean':
                return '(' + b['fields']['VALUE'][0] + ')'
            fields = [str(v[0]) for v in b['fields'].values()]
            if not b['inputs'] and fields:
                return fields[0] if len(fields) == 1 else str(fields)
            if op == 'procedures_call':
                return 'call ' + b['mutation']['proccode']
            args = [ex(v) for k, v in b['inputs'].items()]
            name = op.split('_', 1)[1]
            return name + '(' + ', '.join(fields + args) + ')'
        return str(x)
    return ex

def dump_script(B, bid, out, ind=0, maxlines=10**9):
    ex = make_expr(B)
    while bid and len(out) < maxlines:
        b = B[bid]
        op = b['opcode']
        line = '  ' * ind + op.split('_', 1)[1]
        if b['fields']:
            line += ' ' + ' '.join(f'{k}={v[0]}' for k, v in b['fields'].items())
        if op == 'procedures_call':
            line += ' ' + b['mutation']['proccode']
        ins = [f'{k}={ex(v)}' for k, v in b['inputs'].items() if not k.startswith('SUBSTACK')]
        if ins:
            line += ' | ' + ', '.join(ins)
        out.append(line[:240])
        for k in ('SUBSTACK', 'SUBSTACK2'):
            if k in b['inputs'] and len(b['inputs'][k]) > 1 and b['inputs'][k][1]:
                out.append('  ' * ind + ('{' if k == 'SUBSTACK' else '} else {'))
                dump_script(B, b['inputs'][k][1], out, ind + 1, maxlines)
        if 'SUBSTACK' in b['inputs']:
            out.append('  ' * ind + '}')
        bid = b.get('next')

def hat_name(B, b):
    if b['opcode'] == 'procedures_definition':
        return 'DEF ' + B[b['inputs']['custom_block'][1]]['mutation']['proccode']
    f = ' '.join(str(v[0]) for v in b['fields'].values())
    return b['opcode'] + (' ' + f if f else '')

if __name__ == '__main__':
    p = load(sys.argv[1])
    t = [t for t in p['targets'] if t['name'] == sys.argv[2]][0]
    B = t['blocks']
    flt = sys.argv[3] if len(sys.argv) > 3 else ''
    maxl = int(sys.argv[4]) if len(sys.argv) > 4 else 400
    out = []
    for bid, b in B.items():
        if isinstance(b, dict) and b.get('topLevel') and flt in hat_name(B, b):
            out.append('== ' + hat_name(B, b))
            dump_script(B, b.get('next'), out, 1, maxl)
            if len(out) >= maxl:
                break
    print('\n'.join(out[:maxl]))
