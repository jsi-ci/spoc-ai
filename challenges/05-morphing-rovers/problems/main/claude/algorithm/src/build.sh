#!/bin/bash
# builds both shared libraries next to the sources
cd "$(dirname "$0")"
g++ -O3 -march=native -fopenmp -fno-math-errno -fno-trapping-math -ffp-contract=off -fPIC -c view.cpp -o view.o
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -fPIC -std=c++17 -c rover.cpp -o rover.o
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -fPIC -std=c++17 -c plan2.cpp -o plan2.o
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -fPIC -std=c++17 -c tube.cpp -o tube.o
g++ -shared -fopenmp rover.o plan2.o tube.o view.o -o librover.so -lmvec -lm
g++ -O3 -march=native -ffast-math -fopenmp -shared -fPIC -std=c++17 planner.cpp -o libplanner.so
