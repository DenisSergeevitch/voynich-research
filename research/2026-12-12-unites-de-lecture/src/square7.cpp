// Enumerate every reading of four complete corners, then every legal cut.
#include "dictionary.hpp"

namespace {
using namespace reading;
// Columns: W, A e W, C e Y, A Y, A e Y, C e o W, C e k Y, o k e W, o k Y,
//          C o W, C Y, A C e Y. The latter two enter only at 16 occurrences.
struct Tab {
    const Dictionary &d;
    int direction;
    std::ostream&base;
    std::ostream&all;
    std::ostream&compact;
    void run()const{
        Freq n=0,sh=0,wide=0;
        map<tuple<int,int,int>,Freq> table;
        map<Code,Group> classes,shorter;
        for(const auto&s:d.lex){
            if(s.size()<5)continue;
            for(size_t p=1;p+4<=s.size();p++){
                S t=s.substr(p);
                if(!d.found(t))continue;
                S a=s.substr(0,p);
                for(size_t l=1;l+3<=t.size();l++){
                    S c=t.substr(0,l);
                    for(size_t r=l+1;r+2<=t.size();r++){
                        S w=t.substr(r);
                        if(!d.found(c+w)||!d.found(a+c+w))continue;
                        S e=t.substr(l,r-l);
                        n++;
                        int u=int(d.found(w))+2*int(d.found(a+e+w));
                        ++table[{int(std::min(p,size_t(3))),2,u}];
                        for(size_t h=1;h<w.size();h++){
                            S y=w.substr(h),z=w.substr(0,h);
                            int m=u+4*int(d.found(c+e+y))+8*int(d.found(a+y))+16*int(d.found(a+e+y));
                            int end=1024*int(d.found(c+y))+2048*int(d.found(a+c+e+y));
                            ++table[{int(std::min(p,size_t(3))),3,m+end}];
                            if((m&31)==31){
                                shorter[Code(2*std::min(p,size_t(3))+int(end>=2048))].add({a,c,e,z,y,"-","-","-"});
                                sh++;
                            }
                            if(p<3)continue;
                            for(size_t i=1;i+2<=p;i++){
                                S q=a.substr(0,i),ok=a.substr(i);
                                int additional=128*int(d.found(ok+e+w))+256*int(d.found(ok+y));
                                for(size_t j=i+1;j<p;j++){
                                    S o=a.substr(i,j-i),k=a.substr(j);
                                    Code code=m+additional+end+32*int(d.found(c+e+o+w))+
                                         64*int(d.found(c+e+k+y))+512*int(d.found(c+o+w));
                                    const S extra[]={y+k+e+w,ok+c+e+y,ok+c+e+w,k+c+e+w,
                                              ok+e+y,k+e+w,c+e+o,z+c+e+w,k+c+w,o+w,
                                              ok+e+o+w,a+c+y,y};
                                    for(size_t x=0;x<13;x++)if(d.found(extra[x]))code|=Code(1)<<(12+x);
                                    Val key={q,o,k,c,e,z,y,"-"};
                                    classes[code].add(key);
                                    wide++;
                                }
                            }
                        }
                    }
                }
            }
        }
        for(auto &[k,v]:table)
            base<<direction<<","<<std::get<0>(k)<<","<<std::get<1>(k)<<","<<std::get<2>(k)<<","<<v<<"\n";
        for(auto &[m,u]:classes)
            all<<direction<<","<<m<<","<<u.count<<","<<u.example<<"\n";
        for(auto &[m,u]:shorter)
            compact<<direction<<","<<m/2<<","<<m%2<<","<<u.count<<","<<u.example<<"\n";
        std::cout<<direction<<" square "<<n<<" compact "<<sh<<" expansions "<<wide<<" classes "<<classes.size()<<std::endl;
    }
};
}
int main(int argc,char**argv){
    if(argc!=5)throw std::runtime_error("square7 lexicon.txt raw.csv cuts.csv short.csv");
    Dictionary dict(argv[1]);
    std::ofstream base(argv[2]),all(argv[3]),compact(argv[4]);
    base<<"reverse,width,stage,code,n\n";
    all<<"reverse,hit,n,example\n";
    compact<<"reverse,width,with_qokchey,n,example\n";
    for(int r=0;r<=1;r++){
        dict.orient(r);
        Tab{dict,r,base,all,compact}.run();
    }
    return !base||!all||!compact;
}
