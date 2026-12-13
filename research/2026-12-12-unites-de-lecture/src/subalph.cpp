#include "subalphabet.hpp"
using namespace subalphabet;
int main(int argc,char**argv){
    if(argc!=4)return 2;
    Dictionary d(argv[1]);Index ix(d);
    std::ifstream in(argv[2]);std::ofstream out(argv[3]);
    out<<"id,reverse,n,anchor,extra,steps,options,checks,solved,values\n";
    int rev,sz;S name;
    while(in>>name>>rev>>sz){
        if(sz<1||(rev!=0&&rev!=1))throw std::invalid_argument("spec");
        vector<S> words(sz);
        for(auto&s:words)if(!(in>>s))throw std::invalid_argument("missing words");
        if(d.rev!=rev)ix.init(rev);
        Solver solver(ix,words);bool valid=solver.solve();
        out<<name<<","<<rev<<","<<sz<<","<<solver.anchor<<","<<(solver.extra?S(1,solver.extra):"-")
           <<","<<solver.visits<<","<<solver.options<<","<<solver.checks<<","<<valid<<","<<id(solver.t)<<std::endl;
    }
    return !out;
}
