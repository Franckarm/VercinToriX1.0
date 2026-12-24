"""0.944 : réécrit un programme d'avant dans la grammaire de vtx, ligne à ligne (tests/test_phrases.py : les mêmes mots en sortent) ; « casse » :
des majuscules au hasard en plus."""
import re,sys,random
def convertir(src,casse=False,graine=0):
    R=random.Random(graine); out=[]; react=0; enattente=False
    for l in src.split('\n'):
        code,com=l,''
        m=re.match(r'((?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'|(?!//).)*)(//.*)?$',l)
        if m: code,com=m.group(1),m.group(2) or ''
        nu=re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'','""',code)
        if react==0 and re.match(r'\s*reaction\b',nu): enattente=True
        if enattente or react:
            react+=nu.count('{')-nu.count('}')
            if '{' in nu: enattente=False
            if react<=0: react=0
            out.append(l); continue
        c=code.rstrip()
        if nu.count(';')==1 and nu.rstrip().endswith(';') and nu.count('(')==nu.count(')') and nu.count('{')==nu.count('}') and nu.count('[')==nu.count(']') \
                and not re.match(r'\s*(importer|dunon|taranis|tracer|donnees|cube|taranis\w*)\b',nu):
            c=c[:-1]
            c=re.sub(r'^(\s*)soit (\w+) = (?!\s*$)',r'\1\2 est ',c)
            c=re.sub(r'^(\s*)soit (\w+)(: ?[\w\[\]]+) = (?!\s*$)',r'\1\2\3 est ',c)
            c=re.sub(r'^(\s*)(\w+(?:\.\w+|\[[^\[\]]*\])*) = (?!\s*$)',r'\1\2 devient ',c)
            c=re.sub(r'^(\s*)retour (?=[^(])',r'\1rend ',c)
            c=re.sub(r'^(\s*)retour$',r'\1rend',c)
            m=re.match(r'^(\s*)afficher\((.*)\)$',c)
            if m and '(' not in re.sub(r'"(?:\\.|[^"\\])*"','',m.group(2)) and re.match(r'["\w]',m.group(2)): c=f"{m.group(1)}afficher {m.group(2)}"
        if casse:
            bouts=re.split(r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'|#[0-9A-Fa-f_]+|\b\d\w*)',c)
            for k in range(0,len(bouts),2):
                bouts[k]=re.sub(r'[^\W\d]\w*',lambda m: m.group(0).capitalize() if m.group(0).islower() and len(m.group(0))>2 and R.random()<.15 else m.group(0),bouts[k])
            c=''.join(bouts)
        out.append(c+(' ' if com and c else '')+com)
    return '\n'.join(out)
if __name__=='__main__': print(convertir(open(sys.argv[1],encoding='utf-8').read(),len(sys.argv)>2),end='')


OUVRE = re.compile(r"\s*(?:\}\s*)?(?:\w+\s*:\s*)?(si|sinon|pour|tantque|fonction|structure|enumeration|supposons|selon)\b")


def en_retrait(src):
    """les blocs « … { » … « } » écrits en retrait : « … : » et leurs lignes ; ceux dont le retrait est irrégulier gardent leurs accolades"""
    lignes = src.split("\n")
    cache = lambda m: re.sub(r"[^\n]", " " if m.group()[0] == "/" else "_", m.group())
    nus = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\'|//[^\n]*|/\*.*?\*/', cache, src, flags=re.S).split("\n")
    marge = lambda i: len(nus[i]) - len(nus[i].lstrip())
    pile, paires, react = [], [], 0
    for i, n in enumerate(nus):
        if not pile and re.match(r"\s*reaction\b", n):
            react = 1
        for j, c in enumerate(n):
            if c in "([{":
                pile.append((c, i, j, react or any(x[0] in "([" for x in pile)))
            elif c in ")]}" and pile:
                a = pile.pop()
                if c == "}":
                    paires.append((a, i, j))
                if not pile:
                    react = 0
    out = [list(l) for l in lignes]
    for (c, i, j, non), k, q in paires:
        if non or k == i or nus[i][j + 1:].strip() or nus[k][:q].strip() or not (OUVRE.match(nus[i]) or nus[i][:j].rstrip().endswith("?")) or marge(i) != marge(k):
            continue
        reste = nus[k][q + 1:].strip()
        if reste and not re.match(r"(sinon|retenir)\b", reste):
            continue
        dedans = [marge(x) for x in range(i + 1, k) if nus[x].strip()]
        if not dedans or min(dedans) <= marge(i) or min(dedans) != dedans[0]:
            continue
        out[i][j] = ":"
        if nus[i][:j].rstrip().endswith("?") and not re.match(r"\s*fonction\b", nus[i]):       # « attaque ? » suffit
            out[i][j] = ""
        out[k][q] = ""
        while reste and nus[k][q + 1] == " ":
            q += 1
            out[k][q] = ""
    out = ["".join(x) for x in out]
    return "\n".join(out)
