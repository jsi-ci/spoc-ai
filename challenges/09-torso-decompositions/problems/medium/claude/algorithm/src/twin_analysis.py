import networkx as nx, numpy as np, collections, sys
np.set_printoptions(linewidth=220)
for k in ['easy','medium','hard']:
    e=np.loadtxt(f'official_eval/data/spoc3/torso/{k}.gr',dtype=int); G=nx.Graph(); G.add_edges_from(map(tuple,e)); n=len(G)
    ct=collections.defaultdict(list); op=collections.defaultdict(list)
    for v in G: ct[frozenset(G[v])|{v}].append(v); op[frozenset(G[v])].append(v)
    print(k,'true twin classes',sorted(collections.Counter(len(c) for c in ct.values()).items()),'false',sorted(collections.Counter(len(c) for c in op.values()).items()))
    if k=='easy': continue
    rep={v:c[0] for c in ct.values() for v in c}; Q=nx.Graph(); wt={c[0]:len(c) for c in ct.values()}
    Q.add_nodes_from(wt); Q.add_edges_from((rep[a],rep[b]) for a,b in G.edges if rep[a]!=rep[b])
    print(' quotient',len(Q),Q.number_of_edges(),'deg hist',sorted(collections.Counter(dict(Q.degree()).values()).items())[:30])
    if k=='medium':
        C=nx.community.louvain_communities(G,seed=1,resolution=.6); B=max(C,key=len)
        tw=[v for v in B if len(ct[frozenset(G[v])|{v}])==2]; print(' twins in big block',len(tw),len(B))
        H=Q.subgraph([v for v in Q if v in B and wt[v]==2]); print(' twin-quotient of big block',len(H),H.number_of_edges(),'comps',[len(c) for c in nx.connected_components(H)],'deg',sorted(collections.Counter(dict(H.degree()).values()).items()),'clust',nx.average_clustering(H),'girth-ish tri',sum(nx.triangles(H).values())//3)
        print('  bip',nx.is_bipartite(H),'planar',nx.check_planarity(H)[0],'diam',max(nx.eccentricity(H.subgraph(max(nx.connected_components(H),key=len))).values()))
        nt=[v for v in B if len(ct[frozenset(G[v])|{v}])==1]; print('  untwinned in block',len(nt),[G.degree(v) for v in nt][:40])
