#include "hashtable.h"
int naive_hashing::operator()(char* str, int N){
    if(str == NULL) return 0;
    else return (str[0]+N)%N;
}

// "Bad" hash function for ASCII strings:
// Uses every character in the string (ASCII sum), so changing any single character
// changes the hash value (since N > 127), but sums of short ASCII strings cluster
// tightly in a narrow range [0, ~2500], leaving most of the hash table empty.
int bad_hashing::operator()(char* str, int N){
    if(str == NULL) return 0;
    unsigned long long sum = 0;
    for(int i = 0; str[i] != '\0'; ++i){
        sum += (unsigned char)str[i];
    }
    return (int)(sum % N);
}

// "Good" hash function for ASCII strings:
// Polynomial rolling hash (Horner's method) with prime base B = 131 (> 127).
// Uses every character and its position, distributing strings uniformly across [0, N-1].
int good_hashing::operator()(char* str, int N){
    if(str == NULL) return 0;
    unsigned long long hash = 0;
    const unsigned long long base = 131;
    for(int i = 0; str[i] != '\0'; ++i){
        hash = (hash * base + (unsigned char)str[i]) % N;
    }
    return (int)hash;
}

int linear_probe::operator()(hash_entry* Table, int table_size, int first_choice, int last_choice){
    return (last_choice + 1) % table_size;
}
void linear_probe::init(){
    return;// do nothing
}

// Bidirectional quadratic probing:
// Probe offsets: +1^2, -1^2, +2^2, -2^2, +3^2, -3^2, ... (mod table_size).
// When table_size is a prime of the form 4k + 3 (e.g. 499883, 50023),
// this sequence is guaranteed to visit every slot in [0, table_size - 1].
void bidirectional_quadratic_probe::init(){
    step = 1;
    positive = true;
}
int bidirectional_quadratic_probe::operator()(hash_entry* Table, int table_size, int first_choice, int last_choice){
    long long offset = (step * step) % table_size;
    int next;
    if(positive){
        next = (int)((first_choice + offset) % table_size);
        positive = false;
    }else{
        next = (int)((first_choice - offset + table_size) % table_size);
        positive = true;
        ++step;
    }
    return next;
}

static bool is_prime_int(int n){
    if(n < 2) return false;
    if(n % 2 == 0) return n == 2;
    for(int d = 3; (long long)d * d <= n; d += 2){
        if(n % d == 0) return false;
    }
    return true;
}

// Common overflow area strategy:
// Partition Table[0 .. table_size-1] into:
//   - Base hash table:    Table[0 .. base_size-1] (base_size is the largest prime <= table_size * base_ratio)
//   - Common overflow:    Table[base_size .. table_size-1]
// Any collision in the base table is probed linearly in the common overflow area.
int overflow_area_probe::hash_range(int table_size){
    int target = (int)(table_size * base_ratio);
    if(target < 2) target = 2;
    if(target >= table_size) target = table_size - 1;
    while(target > 2 && !is_prime_int(target)){
        --target;
    }
    base_size = target;
    return base_size;
}
void overflow_area_probe::init(){
    next_pos = base_size;
}
int overflow_area_probe::operator()(hash_entry* Table, int table_size, int first_choice, int last_choice){
    if(next_pos >= table_size) return -1;
    return next_pos++;
}