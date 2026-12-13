#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <chrono>
#include "hashtable.h"

int main(int argc, char* argv[]){
    const char* hash_name = "naive";
    const char* collision_name = "linear";
    int table_size = TABLE_SIZE;
    double overflow_ratio = 0.4;
    bool print_timing = false;
    bool print_probes = false;

    for(int i = 1; i < argc; ++i){
        if((strcmp(argv[i], "--hash") == 0 || strcmp(argv[i], "-h") == 0) && i + 1 < argc){
            hash_name = argv[++i];
        }else if((strcmp(argv[i], "--collision") == 0 || strcmp(argv[i], "-c") == 0) && i + 1 < argc){
            collision_name = argv[++i];
        }else if((strcmp(argv[i], "--size") == 0 || strcmp(argv[i], "-s") == 0) && i + 1 < argc){
            table_size = atoi(argv[++i]);
        }else if(strcmp(argv[i], "--overflow-ratio") == 0 && i + 1 < argc){
            overflow_ratio = atof(argv[++i]);
        }else if(strcmp(argv[i], "--timing") == 0 || strcmp(argv[i], "-t") == 0){
            print_timing = true;
        }else if(strcmp(argv[i], "--probes") == 0 || strcmp(argv[i], "-p") == 0){
            print_probes = true;
        }else{
            fprintf(stderr, "Usage: %s [--hash naive|bad|good] [--collision linear|quad|overflow] [--size N] [--overflow-ratio R] [--timing] [--probes]\n", argv[0]);
            return 1;
        }
    }

    hashing_strategy* hashing = NULL;
    if(strcmp(hash_name, "naive") == 0){
        hashing = new naive_hashing();
    }else if(strcmp(hash_name, "bad") == 0){
        hashing = new bad_hashing();
    }else if(strcmp(hash_name, "good") == 0){
        hashing = new good_hashing();
    }else{
        fprintf(stderr, "Unknown hash strategy: %s\n", hash_name);
        return 1;
    }

    collision_strategy* collision = NULL;
    if(strcmp(collision_name, "linear") == 0){
        collision = new linear_probe();
    }else if(strcmp(collision_name, "quad") == 0){
        collision = new bidirectional_quadratic_probe();
    }else if(strcmp(collision_name, "overflow") == 0){
        collision = new overflow_area_probe(overflow_ratio);
    }else{
        fprintf(stderr, "Unknown collision strategy: %s\n", collision_name);
        return 1;
    }

    hashtable table(table_size, hashing, collision);

    auto start = std::chrono::steady_clock::now();

    int type;
    static char buffer[65536];
    int data;
    while(scanf("%d", &type) == 1){
        if(type == 0){
            if(scanf("%s%d", buffer, &data) != 2) break;
            table.insert(hash_entry(buffer, data));
        }else if(type == 1){
            if(scanf("%s", buffer) != 1) break;
            printf("%d\n", table.query(buffer));
        }else break;
    }

    auto end = std::chrono::steady_clock::now();
    if(print_timing){
        double elapsed_ms = std::chrono::duration<double, std::milli>(end - start).count();
        fprintf(stderr, "ELAPSED_MS=%.3f\n", elapsed_ms);
    }
    if(print_probes){
        fprintf(stderr, "INSERT_PROBES=%lld\nQUERY_PROBES=%lld\nTOTAL_PROBES=%lld\n",
                table.insert_probes, table.query_probes, table.total_probes());
    }

    return 0;
}
