// Can ONE absent output rescue the full seven-unit panel?
// Separately enumerate TWO source omissions when qokedy is present but
// qokchedy is not. The Python wrapper handles the both-missing case.
#include "dictionary.hpp"
namespace {
using namespace reading;
struct Audit {
    const Dictionary &lex;
    std::ostream &out;
    vector<S> suffix;
    Freq complete=0,absent=0,two=0,six=0,chain=0;
    explicit Audit(const Dictionary&d,std::ostream&f):lex(d),out(f){
        for(auto &s:d.lex)suffix.emplace_back(s.rbegin(),s.rend());
        std::sort(suffix.begin(),suffix.end());
    }
    // Once a new word has been admitted, every other miss must equal it.
    bool ok(S &hole,const S&s)const{
        if(lex.found(s))return true;
        if(hole.empty())hole=s;
        return hole==s;
    }
    void put(const char *mode,const Val&t){
        out<<lex.rev<<","<<mode<<","<<id(t)<<"\n";
    }
    void known(){
        // Split qokCedy as qok | C | e | dy, then d and y, q and ok, o and k.
        for(auto &s:lex.lex){
            size_t n=s.size();
            for(size_t i=3;i+4<=n;i++){
                S h0,stem=s.substr(0,i);
                ok(h0,s.substr(i)); // Cedy
                for(size_t j=i+1;j+3<=n;j++){
                    S h1=h0,c=s.substr(i,j-i);
                    if(!ok(h1,stem+s.substr(j)))continue; // qokedy
                    for(size_t h=j+1;h+2<=n;h++){
                        S h2=h1,dy=s.substr(h);
                        if(!ok(h2,dy)||!ok(h2,c+dy)||!ok(h2,s.substr(0,j)+dy))continue;
                        S e=s.substr(j,h-j),ce=c+e;
                        for(size_t u=h+1;u<n;u++){
                            S h3=h2,y=s.substr(u),d=s.substr(h,u-h);
                            if(!ok(h3,c+y)||!ok(h3,ce+y)||!ok(h3,stem+y)||
                               !ok(h3,stem+e+y)||!ok(h3,d+s.substr(i))||
                               !ok(h3,s.substr(0,h)+y)||!ok(h3,s.substr(0,j)+y))continue;
                            for(size_t a=1;a+2<=i;a++){
                                S h4=h3,p=s.substr(a,i-a);
                                if(!ok(h4,p+y)||!ok(h4,p+e+y)||!ok(h4,p+e+dy)||
                                    !ok(h4,p+ce+y)||!ok(h4,s.substr(a)))continue;
                                for(size_t b=a+1;b<i;b++){
                                    S h5=h4,o=s.substr(a,b-a),k=s.substr(b,i-b);
                                    if(!ok(h5,ce+o)||!ok(h5,ce+o+dy)||!ok(h5,ce+k+y)||
                                       !ok(h5,c+o+dy)||!ok(h5,y+k+e+dy)||!ok(h5,s.substr(b))||
                                       !ok(h5,k+e+dy)||!ok(h5,k+c+dy)||!ok(h5,o+dy)||
                                       !ok(h5,p+e+o+dy))continue;
                                    ++complete;
                                    put("known",{s.substr(0,a),o,k,c,e,d,y,"-"});
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    // Return every nonempty c such that c + tail is in the dictionary.
    template<class F>void extensions(const S&tail,F f)const{
        S x(tail.rbegin(),tail.rend());
        auto it=std::upper_bound(suffix.begin(),suffix.end(),x);
        for(;it!=suffix.end()&&it->compare(0,x.size(),x)==0;++it)
            f(S(it->rbegin(),it->rend()-x.size()));
    }
    int miss(const S &s)const{return !lex.found(s);}
    void unknown(){
        // Every group except ykedy dCedy okeody and qokCedy has a
        // strictly shorter output than the last, by positive widths.
        // Check all qokedy readings with <=1 miss of the other 10 forms,
        // or with hits on all 8 proper ones, even if ykedy & okeody fail.
        for(auto &s:lex.lex){
            size_t n=s.size();
            for(size_t a=1;a+5<=n;a++){
                int m0=miss(s.substr(a)); // okedy
                for(size_t b=a+1;b+4<=n;b++){
                    int m1=m0+miss(s.substr(b)); // kedy
                    if(m1>1)continue;
                    S o=s.substr(a,b-a);
                    for(size_t h=b+2;h+2<=n;h++){
                        S dy=s.substr(h);
                        int m2=m1+miss(dy)+miss(o+dy);
                        if(m2>1)continue;
                        S repeated=s.substr(a,h-a)+o+dy;
                        int off=miss(repeated);
                        if(m2&&off)continue;
                        for(size_t j=h+1;j<n;j++){
                            S y=s.substr(j);
                            int m3=m2+miss(s.substr(0,h)+y)+miss(s.substr(a,h-a)+y);
                            if(m3>1 || (m3&&off))continue;
                            S yked=y+s.substr(b);
                            int others=off+miss(yked);
                            if(m3&&others)continue;
                            for(size_t l=b+1;l<h;l++){
                                int m=m3+miss(s.substr(0,l)+y)+miss(s.substr(a,l-a)+y);
                                if(m>1 || (m&&others))continue;
                                ++six;
                                S k=s.substr(b,l-b),e=s.substr(l,h-l),d=s.substr(h,j-h);
                                S head=s.substr(0,l),ok=s.substr(a,l-a);
                                auto go=[&](const S&c,bool second){
                                    S ce=c+e,ced=ce+dy;
                                    if(second&&!miss(ced))return; // uniquely constructed via Cedy
                                    S center=head+ced;
                                    if(!miss(center))return;
                                    int fail=m+int(second);
                                    if(fail&&others)return;
                                    const S rest[]={c+dy,head+c+dy,ce+y,ce+o+dy,ce+k+y,c+o+dy,
                                        c+y,head+ce+y,ok+ce+y,ok+ced,k+ced,ce+o,k+c+dy,head+c+y};
                                    for(const S&q:rest){
                                        fail+=miss(q);
                                        if(fail>1 || (fail&&others))return;
                                    }
                                    ++chain;
                                    S doubled=d+ced;
                                    Val v={s.substr(0,a),o,k,c,e,d,y,"-"};
                                    if(fail+others+miss(doubled)<=1){
                                        ++two;put("two",v);
                                    }
                                    if(fail==0&&(!miss(repeated)||repeated==center)&&
                                       (!miss(yked)||yked==center)&&(!miss(doubled)||doubled==center)){
                                        ++absent;put("unknown",v);
                                    }
                                };
                                extensions(e+dy,[&](const S&c){go(c,false);});
                                if(!m&&!others)extensions(dy,[&](const S&c){go(c,true);});
                            }
                        }
                    }
                }
            }
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)throw std::runtime_error("hole lexicon.txt matches.csv counts.csv");
    Dictionary lex(argv[1]);
    std::ofstream f(argv[2]),s(argv[3]);
    f<<"reverse,mode,values\n";s<<"reverse,known,six,chain,unknown,two\n";
    for(int r=0;r<=1;r++){
        lex.orient(r);
        Audit a(lex,f);
        a.known();
        std::cout<<r<<" known "<<a.complete<<std::endl;
        a.unknown();
        s<<r<<","<<a.complete<<","<<a.six<<","<<a.chain<<","<<a.absent<<","<<a.two<<"\n";
        std::cout<<r<<" six "<<a.six<<" chain "<<a.chain<<" unknown "<<a.absent<<" two "<<a.two<<std::endl;
    }
    return !f||!s;
}
