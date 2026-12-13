// All words read q o k e d y. No use of ch as an anchor.
#include "dictionary.hpp"
namespace {
using namespace reading;
struct Six {
    const Dictionary&dict;
    std::ostream&out;
    std::ostream&shorter;
    map<Code,Group> rates;
    Freq core=0,longer=0;int rev;
    explicit Six(const Dictionary&d,std::ostream&f,std::ostream&g):
        dict(d),out(f),shorter(g),rev(d.rev){}
    void run(){
        // qokedy is required, and all six values must be nonempty.
        for(auto &s:dict.lex){
            int n=int(s.size());if(n<6)continue;
            for(int i=1;i+5<=n;++i){
                S okedy=s.substr(i);
                if(!dict.found(okedy))continue;
                for(int j=i+1;j+4<=n;++j){
                    S kedy=s.substr(j);
                    if(!dict.found(kedy))continue;
                    S o=s.substr(i,j-i);
                    for(int h=n-2;h>=j+2;--h){
                        S dy=s.substr(h);
                        if(!dict.found(dy)||!dict.found(o+dy)||!dict.found(s.substr(i,h-i)+o+dy))continue;
                        for(int t=h+1;t<n;t++){
                            S y=s.substr(t);
                            if(!dict.found(y+kedy)||!dict.found(s.substr(0,h)+y)||!dict.found(s.substr(i,h-i)+y))continue;
                            for(int u=j+1;u<h;u++){
                                if(!dict.found(s.substr(0,u)+y)||!dict.found(s.substr(i,u-i)+y))continue;
                                S q=s.substr(0,i),k=s.substr(j,u-j),e=s.substr(u,h-u),d=s.substr(h,t-h);
                                int add=int(dict.found(k+e+o+dy))+2*int(dict.found(s.substr(0,h)+o+dy))+
                                        4*int(dict.found(s.substr(0,j)))+8*int(dict.found(o))+16*int(dict.found(y));
                                Val vals={q,o,k,e,d,y,"-","-"};
                                rates[add].add(vals);
                                out<<rev<<","<<id(vals)<<","<<add<<"\n";++core;if((add&7)==7)++longer;
                            }
                        }
                    }
                }
            }
        }
        for(auto &[m,r]:rates)shorter<<rev<<","<<m<<","<<r.count<<","<<r.example<<"\n";
        std::cout<<rev<<" first "<<core<<" extended "<<longer<<std::endl;
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)throw std::runtime_error("six lexicon.txt keys.csv rates.csv");
    Dictionary dict(argv[1]);
    std::ofstream out(argv[2]),shorter(argv[3]);
    out<<"reverse,values,hit\n";
    shorter<<"reverse,hit,n,example\n";
    for(int rev=0;rev<2;rev++){
        dict.orient(rev);
        Six z(dict,out,shorter);z.run();
    }
    return !out||!shorter;
}
