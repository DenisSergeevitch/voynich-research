// Every nonempty six-value table covering the unaltered 15 core forms.
// Begin with qoked = q o k e d and recover C from C+e+o+d using suffix constraints.
#include "dictionary.hpp"
namespace {
using namespace reading;
const S alph="qokCed";
const vector<S> base={"Ceo","qo","Ced","okCd","qokCd","qoked","Cd","Ceod","Co",
                     "kCeo","ok","okCo","qod","qok","qoko"};
struct Resolve {
    const Dictionary&d;
    std::ostream& out;
    Freq n=0,calls=0;
    Val t{};
    S &q=t[0],&o=t[1],&k=t[2],&c=t[3],&e=t[4],&z=t[5];
    explicit Resolve(const Dictionary&dict,std::ostream&f):d(dict),out(f){}
    void record(){
        for(auto &w:base){
            S s;for(char u:w)s+=t[alph.find(u)];
            if(!d.found(s))throw std::logic_error("unchecked constraint "+w);
        }
        out<<d.rev<<","<<id(t)<<"\n";++n;
    }
    void run(){
        vector<S> book(d.lex.begin(),d.lex.end());
        std::sort(book.begin(),book.end());
        for(auto &w:book){
            size_t L=w.size();if(L<5)continue;
            for(size_t i=2;i+3<=L;i++){
                S qo=w.substr(0,i);if(!d.found(qo))continue;
                for(size_t j=i+1;j+2<=L;j++){
                    S a=w.substr(0,j);if(!d.found(a))continue;
                    k=w.substr(i,j-i);
                    for(size_t f=1;f<i;f++){
                        q=w.substr(0,f);o=w.substr(f,i-f);
                        const S b=o+k;
                        if(!d.found(a+o)||!d.found(b))continue;
                        for(size_t g=j+1;g<L;g++){
                            e=w.substr(j,g-j);z=w.substr(g);
                            if(!d.found(qo+z))continue;
                            // C e o d is required. Search reversed entries
                            // by prefix instead of scanning every word.
                            S tail=e+o+z, rev(tail.rbegin(),tail.rend());
                            auto p=std::upper_bound(back.begin(),back.end(),rev);
                            for(;p!=back.end()&&!p->compare(0,rev.size(),rev);p++){
                                ++calls;
                                c=S(p->rbegin(),p->rend()-rev.size());
                                if(!d.found(c+z)||!d.found(c+o)||!d.found(c+e+z)||!d.found(c+e+o))continue;
                                if(!d.found(b+c+z)||!d.found(b+c+o)||!d.found(a+c+z))continue;
                                if(!d.found(k+c+e+o))continue;
                                record();
                            }
                        }
                    }
                }
            }
        }
        std::cout<<d.rev<<" templates with C "<<calls<<" keys "<<n<<std::endl;
    }
    vector<S> back;
    void solve(){
        for(auto &s:d.lex)back.emplace_back(s.rbegin(),s.rend());
        std::sort(back.begin(),back.end());
        run();
    }
};
}
int main(int argc,char**argv){
    if(argc!=3)return 2;
    Dictionary d(argv[1]);
    std::ofstream out(argv[2]);out<<"reverse,values\n";
    for(int rev:{0,1}){d.orient(rev);Resolve(d,out).solve();}
    return !out;
}
