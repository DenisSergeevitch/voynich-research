// Direct verification without the longest word. Use every possible
// literal parsing of okeody, then suffix extensions to supply ch and q.
#include "dictionary.hpp"
namespace {
using namespace reading;
struct Solve {
    const Dictionary&d;
    using Sorted=vector<S>;
    Sorted backward;
    std::ostream &out;
    Freq starts=0,yprefix=0,longer=0,shorter=0,all=0,complete=0;
    Solve(const Dictionary&v,std::ostream&f):d(v),out(f){
        backward.reserve(d.lex.size());
        for(auto s:d.lex){std::reverse(s.begin(),s.end());backward.push_back(std::move(s));}
        std::sort(backward.begin(),backward.end());
    }
    template<class F>void extending(const S&tail,F f){
        S target(tail.rbegin(),tail.rend());
        auto i=std::upper_bound(backward.begin(),backward.end(),target);
        while(i!=backward.end() && i->compare(0,target.size(),target)==0){
            f(S(i->rbegin(),i->rend()-target.size()));++i;
        }
    }
    void run(){
        for(const S&s:d.lex){
            size_t n=s.size();
            for(size_t m=1;m*2+4<=n;m++){
                S o=s.substr(0,m);
                for(size_t b=m+2;b+m+2<=n;b++){
                    if(s.compare(b,m,o))continue;
                    S w=s.substr(b+m);
                    S ke=s.substr(m,b-m);
                    for(size_t j=1;j<w.size();j++){
                        S z=w.substr(0,j),y=w.substr(j);
                        starts+=ke.size()-1;
                        if(!d.found(y+ke+w))continue;
                        yprefix+=ke.size()-1;
                        for(size_t l=1;l<ke.size();l++){
                            S k=ke.substr(0,l),e=ke.substr(l);
                            extending(e+o+w,[&](const S&c){
                                ++longer;
                                if(!d.found(k+c+w))return;
                                ++shorter;
                                extending(o+k+c+e+y,[&](const S&q){
                                    ++all;
                                    bool hit=d.found(q+o+k+c+e+w);
                                    complete+=hit;
                                    out<<d.rev<<","<<id({q,o,k,c,e,z,y,"-"})<<","<<int(hit)<<"\n";
                                });
                            });
                        }
                    }
                }
            }
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)throw std::runtime_error("five lexicon.txt keys.csv totals.csv");
    Dictionary dict(argv[1]);
    std::ofstream out(argv[2]),summary(argv[3]);
    out<<"reverse,values,anchor\n";summary<<"reverse,okeody,ykedy,cheody,kchdy,qokchey,qokchedy\n";
    for(int r=0;r<=1;r++){
        dict.orient(r);
        Solve t(dict,out);t.run();
        summary<<r<<","<<t.starts<<","<<t.yprefix<<","<<t.longer<<","<<t.shorter<<","<<t.all<<","<<t.complete<<"\n";
        std::cout<<r<<" before anchor "<<t.all<<" after "<<t.complete<<std::endl;
    }
    return !out||!summary;
}
