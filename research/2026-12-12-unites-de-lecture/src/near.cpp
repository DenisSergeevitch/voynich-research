// Enumerate every full rectangle and every rectangle missing one word.
// No beam, scoring rule, length cap, injectivity or upper bound on intersections.
#include "dictionary.hpp"

namespace {
using namespace reading;
using Arm=pair<S,S>; // bar and loop strings
struct Cross {
    map<S,vector<S>> row,col;
    void insert(const S&h,const S&v){
        row[h].push_back(v);
        col[v].push_back(h);
    }
};
struct Report {
    const Dictionary &dict;
    std::ostream&survivors;
    std::ostream*fragments;
    Code omitted;
    Histogram freq;
    Freq valid=0,almost=0,broken=0;
    void add(const Val&v,Code base){
        auto f=dict.missing(v,16,dict.tests.size()) | base;
        freq[{sign_tag(v),f}].add(v);
        if(!(f&((Code(1)<<25)-1)))
            survivors<<dict.rev<<","<<f<<","<<id(v)<<"\n";
        if(fragments && !(f&~omitted))
            *fragments<<dict.rev<<","<<f<<","<<id(v)<<"\n";
        if(!base)valid++;else almost++;
    }
    void cross(const S&q,const S&d,const S&y,const S&o,const Cross&g){
        // In each L, the pivot (k,e) and both neighbours are complete.
        // If all four cells are present use (k,e) as labelled. Otherwise
        // the pivot is unique, and all four labellings must be tried.
        for(auto &[k,loops]:g.row)for(auto &e:loops)for(auto&t:g.col.at(e)){
            const auto &opposite=g.row.at(t);
            for(auto &u:loops){
                Val v={q,o,k,t,e,u,d,y};
                if(std::find(opposite.begin(),opposite.end(),u)!=opposite.end()){
                    add(v,0);continue;
                }
                const Code b=dict.missing(v,10,12)|dict.missing(v,14,16);
                assert(b);
                if(pop(b)!=1){++broken;continue;}
                for(auto sh:{0,2,8,10}){
                    if(sh&8)std::swap(v[2],v[3]);
                    if(sh&2)std::swap(v[4],v[5]);
                    add(v,b>>sh);
                    if(sh&8)std::swap(v[2],v[3]);
                    if(sh&2)std::swap(v[4],v[5]);
                }
            }
        }
    }
    void run(){
        // Factor longest forms Q B D Y into all possible nonempty Q, D, Y
        // and bases B of length >=3.  Require B D Y, B Y, Q B Y in the
        // inventory now. Group the resulting four-way complete cells by
        // Q, D, Y. No unverified membership is accepted.
        map<S,vector<const S*>> tails;
        for(const auto&s:dict.lex)for(size_t n=1;n+5<=s.size();n++){
            auto i=dict.lex.find(s.substr(n));
            if(i!=dict.lex.end())tails[s.substr(0,n)].push_back(&*i);
        }
        for(auto &[q,pool]:tails){
            map<pair<S,S>,vector<S>> ds;
            for(auto ptr:pool){
                const S &s=*ptr;
                for(size_t n=3;n+2<=s.size();n++){
                    S b=s.substr(0,n);
                    for(size_t j=n+1;j<s.size();j++){
                        S y=s.substr(j);
                        S shortform=b+y;
                        if(dict.found(shortform) && dict.found(q+shortform))
                            ds[{s.substr(n,j-n),y}].push_back(b);
                    }
                }
            }
            for(auto &[dy,ls]:ds){
                std::sort(ls.begin(),ls.end());
                assert(std::adjacent_find(ls.begin(),ls.end())==ls.end());
                map<S,Cross> sets;
                for(const auto &b:ls){
                    for(size_t j=1;j+2<=b.size();j++){
                        auto &x=sets[b.substr(0,j)];
                        for(size_t k=j+1;k<b.size();k++)
                            x.insert(b.substr(j,k-j),b.substr(k));
                    }
                }
                for(auto &[o,x]:sets)cross(q,dy.first,dy.second,o,x);
            }
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=4 && argc!=6)throw std::runtime_error("near lexicon.txt profile.csv pass.csv [missing_mask additional.csv]");
    Dictionary dict(argv[1]);
    if(dict.tests.size()<25)throw std::runtime_error("Wrong test panel");
    std::ofstream profile(argv[2]),pass(argv[3]);
    profile<<"reverse,tag,failed,n,example\n";
    pass<<"reverse,failed,example\n";
    std::ofstream extra;
    Code omitted=0;
    if(argc==6){
        omitted=std::stoull(argv[4]);
        extra.open(argv[5]);
        extra<<"reverse,failed,example\n";
    }
    for(int rev=0;rev<2;rev++){
        dict.orient(rev);
        Report r{dict,pass,argc==6?&extra:nullptr,omitted,{}};
        r.run();
        write(profile,r.freq,rev);
        std::cout<<rev<<" complete "<<r.valid<<" partial "<<r.almost<<" other L "<<r.broken<<" patterns "<<r.freq.size()<<std::endl;
    }
    if(!profile||!pass||(argc==6&&!extra))return 1;
}
