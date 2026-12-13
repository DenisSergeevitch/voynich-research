// Enumerate all fixed assignments, deferring checks on the wildcard.
#include "subalphabet.hpp"
using namespace subalphabet;
int main(int argc,char**argv){
    if(argc!=5)return 2;
    Dictionary d(argv[1]); Index ix(d);
    std::ifstream in(argv[2]);
    std::ofstream keys(argv[3]), log(argv[4]);
    keys<<"id,reverse,values\n";
    log<<"id,reverse,n,anchor,extra,steps,options,checks,count\n";
    int rev,sz;S name;
    while(in>>name>>rev>>sz){
        if(sz<1||(rev!=0&&rev!=1))throw std::invalid_argument("spec");
        vector<S> words(sz);
        for(auto&s:words)if(!(in>>s))throw std::invalid_argument("missing words");
        if(d.rev!=rev)ix.init(rev);
        Solver solver(ix,words);
        solver.stream=&keys;
        solver.label=name;
        if(solver.solve())throw std::logic_error("search stopped early");
        log<<name<<","<<rev<<","<<sz<<","<<solver.anchor<<","<<(solver.extra?S(1,solver.extra):"-")
           <<","<<solver.visits<<","<<solver.options<<","<<solver.checks<<","<<solver.successes<<std::endl;
    }
    return !keys || !log;
}
