CXX = g++
CXXFLAGS = -O2 -std=c++11

main: hashtable.o main.cpp hashtable.h
	$(CXX) $(CXXFLAGS) main.cpp hashtable.o -o main

hashtable.o: hashtable.cpp hashtable.h
	$(CXX) $(CXXFLAGS) hashtable.cpp -o hashtable.o -c

clean:
	rm -f main hashtable.o
