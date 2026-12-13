#include <cstring>
#include <cstdio>
const int TABLE_SIZE = 499883; // = 124970 * 4 + 3
struct hash_entry{
    char* my_string;
    int my_data; 
    hash_entry(){
        my_string = NULL;my_data = 0;
    }
    hash_entry(char* str, int data):my_data(data){
        my_string = new char[strlen(str)+1];
        strcpy(my_string,str);
    }
};
struct hashing_strategy{
    virtual int operator()(char* str, int N)=0;
};
struct naive_hashing: public hashing_strategy{
    int operator()(char* str, int N) override;
};
struct bad_hashing: public hashing_strategy{
    int operator()(char* str, int N) override;
};
struct good_hashing: public hashing_strategy{
    int operator()(char* str, int N) override;
};
struct collision_strategy{
    virtual void init()=0;// pure virtual function
    virtual int operator()(hash_entry* Table, int table_size, int first_choice, int last_choice)=0;
    virtual int hash_range(int table_size){ return table_size; }
};
struct linear_probe: public collision_strategy{
    void init() override;
    int operator()(hash_entry* Table, int table_size, int first_choice, int last_choice) override;
};
struct bidirectional_quadratic_probe: public collision_strategy{
    long long step;
    bool positive;
    void init() override;
    int operator()(hash_entry* Table, int table_size, int first_choice, int last_choice) override;
};
struct overflow_area_probe: public collision_strategy{
    double base_ratio;
    int base_size;
    int next_pos;
    overflow_area_probe(double ratio = 0.4)
        : base_ratio(ratio), base_size(0), next_pos(0) {}
    int hash_range(int table_size) override;
    void init() override;
    int operator()(hash_entry* Table, int table_size, int first_choice, int last_choice) override;
};
struct hashtable{
    hash_entry* Table;
    int table_size;
    int hash_size;
    long long insert_probes;
    long long query_probes;
    hashing_strategy* my_hashing; // 如果改为hashing_strategy my_hashing, 即不是用指针作为hashtable的成员, 而是让hashing_strategy结构体直接作为hashtable的成员. 会发生什么bug?
    collision_strategy* my_collision;
    hashtable(int size, hashing_strategy* hashing, collision_strategy* collision)
        :table_size(size),insert_probes(0),query_probes(0),my_hashing(hashing),my_collision(collision)
    {
        hash_size = my_collision->hash_range(table_size);
        Table = new hash_entry[table_size];
    }
    long long total_probes() const {
        return insert_probes + query_probes;
    }
    bool insert(hash_entry entry){ 
       int first_choice = (*my_hashing)(entry.my_string,hash_size);
       int last_choice = first_choice;
       my_collision->init();
       ++insert_probes;
       while(Table[last_choice].my_string!=NULL){ // loop infinitely? return false when no more space?
           last_choice = (*my_collision)(Table, table_size, first_choice, last_choice);
           if(last_choice < 0) return false;
           ++insert_probes;
       }
       Table[last_choice] = entry;
       return true;
    }
    int query(char* query_string){
        int first_choice = (*my_hashing)(query_string,hash_size);
        int last_choice = first_choice;
        my_collision->init();
        ++query_probes;
        while(Table[last_choice].my_string!=NULL && 
            strcmp(Table[last_choice].my_string, query_string)!=0){ // 未处理的情况: 哈希表已满?
            last_choice = (*my_collision)(Table, table_size, first_choice, last_choice);
            if(last_choice < 0) return -1;
            ++query_probes;
        }
        if(Table[last_choice].my_string == NULL){
            return -1;
        }
        else {
            return Table[last_choice].my_data;
        }
    }
};
