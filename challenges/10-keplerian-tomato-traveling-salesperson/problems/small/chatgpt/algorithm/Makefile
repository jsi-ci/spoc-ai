.PHONY: all tests
all: kernel.so dense_kernel.so

CXXFLAGS=-O3 -march=native -std=c++17 -fno-math-errno -fPIC
kernel.so: kernel.cpp timing.hpp fast.hpp $(wildcard cross.hpp) $(wildcard beam.hpp)
	$(CXX) $(CXXFLAGS) -shared kernel.cpp -o kernel.tmp && mv kernel.tmp kernel.so

dense_kernel.so: dense.cpp timing.hpp fast.hpp cross.hpp
	$(CXX) $(CXXFLAGS) -shared dense.cpp -o dense_kernel.tmp && mv dense_kernel.tmp dense_kernel.so

tests: all
	$(CXX) $(CXXFLAGS) -I. -shared small_experiments/smdirect.cpp -o small_experiments/smdirect.so
	$(CXX) $(CXXFLAGS) -I. -shared small_experiments/smlong.cpp -o small_experiments/smlong.so
	$(CXX) $(CXXFLAGS) -shared fast_test.cpp -o fast_test.so
