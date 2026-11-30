W=dict(P=15,O=15,A=15,S=15,F=15,I=10,U=5,R=5,E=5)
C={
"H0 Hisaab (original)":            dict(P=8,O=4,A=7,S=8,F=6,I=7,U=7,R=6,E=4),
"H1 Sauda: trade-agreement reconstruction":dict(P=8,O=7,A=8,S=9,F=5,I=8,U=8,R=6,E=5),
"T2-01 CI Failure Detective":      dict(P=7,O=5,A=7,S=8,F=8,I=6,U=7,R=8,E=6),
"N1 Milaan: two-party ledger reconciliation":dict(P=8,O=8,A=8,S=8,F=7,I=9,U=8,R=8,E=6),
"N2 Scheme-claim recovery":        dict(P=7,O=9,A=7,S=8,F=6,I=8,U=7,R=7,E=5),
"N3 GST notice responder":         dict(P=8,O=6,A=7,S=7,F=6,I=7,U=6,R=6,E=4),
"E1 Bisect Hunter":                dict(P=7,O=7,A=9,S=6,F=7,I=8,U=7,R=9,E=6),
"E2 Flake Fixer with proof":       dict(P=8,O=6,A=9,S=7,F=6,I=9,U=7,R=8,E=6),
"E6 PII Leak Plumber":             dict(P=7,O=8,A=8,S=9,F=7,I=8,U=7,R=8,E=7),
"E10 Recipe Drift Sentinel":       dict(P=6,O=8,A=8,S=8,F=8,I=7,U=6,R=8,E=9),
"E9 Retrieval Model Migration":   dict(P=6,O=8,A=7,S=10,F=7,I=7,U=6,R=8,E=9),
"T2-06 Postmortem-to-Test":        dict(P=6,O=8,A=8,S=6,F=5,I=6,U=6,R=8,E=5),
}
def tot(s,w): return sum(s[k]*w[k] for k in w)/10*100/sum(w.values())
def rank(w,label):
    r=sorted(C,key=lambda c:-tot(C[c],w))
    print(f"\n## {label}"); [print(f"{i+1}. {c}: {tot(C[c],w):.1f}") for i,c in enumerate(r)]
rank(W,"Base weights")
for name,ch in [("Equal weights",{k:1 for k in W}),("Feasibility 30",{**W,'F':30}),("Originality 30",{**W,'O':30}),("SIE 30",{**W,'S':30}),("Problem+Impact 25/20",{**W,'P':25,'I':20}),("Agentic 30",{**W,'A':30})]:
    r=sorted(C,key=lambda c:-tot(C[c],ch)); print(f"{name}: "+" · ".join(f"{c.split(' ')[0]} {tot(C[c],ch):.1f}" for c in r[:6]))
