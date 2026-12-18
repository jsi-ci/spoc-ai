# Small graph

The 1,357 vertices form eight square grids of side 8 through 15, each attached at one corner to a 257-vertex tree. The solver identifies grid vertices by 4-cycles, separates the grids and recovers coordinates from distances to two corners.

For target width \(k\ge 1\), every grid with side \(n\le k\) stays intact. A row sweep finishes at its attachment corner. On each larger grid the solver keeps the triangle \(i+j<k\) at the attachment and the far corner. For \(k=n-1\) it replaces the far corner with two vertices \((0,n-1)\) and \((1,n-1)\). This saves one more vertex in each of eight cases. All discarded grid vertices go before the threshold. No grid has more than 225 vertices, so this prefix stays below the width cap.

Eliminating the discarded vertices can fill edges only among the \(k\) diagonal vertices and one extra boundary vertex. The triangle interior can be peeled in increasing diagonal order with at most \(k\) remaining neighbors. In the two-vertex extension, \((0,n-1)\) has only two neighbors, one shared with the triangle diagonal. The remaining boundary has at most \(k+1\) vertices.

To handle the attachment edge, the code forms the chordal completion of that local order and repeatedly removes a vertex whose remaining neighbors form a clique, saving the attachment for last. This preserves the width bound and leaves only the edge to the tree at the last grid step. A leaf-first tree order finishes the permutation. Width zero uses only the last vertex.

All 16 widths fit under the 20-vector limit. The resulting score is **−1,829,923**. The construction gives a feasible front without a proof of global optimality.
