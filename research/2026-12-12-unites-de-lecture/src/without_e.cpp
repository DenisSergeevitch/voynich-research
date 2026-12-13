// Positive cut enumeration using qokchdy, with incremental suffix/prefix checks.
#include "dictionary.hpp"
namespace {
using namespace reading;
const S alph="qokCedy";
struct Solver {
    const Dictionary& d;
    const vector<S>& rules;
    std::ostream &out;
    Val t{};
    S &q=t[0],&o=t[1],&k=t[2],&c=t[3],&z=t[5],&y=t[6];
    Freq steps=0,total=0;
    Solver(const Dictionary&D,const vector<S>&v,std::ostream&f):d(D),rules(v),out(f){}
    void add(){
        ++steps;
        for(auto&w:rules){
            S m;
            for(char a:w)m+=t[alph.find(a)];
            if(!d.found(m))return;
        }
        out<<d.rev<<","<<id(t)<<"\n";
        ++total;
    }
    void run(){
        vector<S> book(d.lex.begin(),d.lex.end());
        std::sort(book.begin(),book.end());
        for(const auto&w:book){
            size_t n=w.size();if(n<6)continue;
            for(size_t h=3;h+3<=n;h++){
                S qok=w.substr(0,h);
                if(!d.found(qok)||!d.found(w.substr(h)))continue;
                for(size_t f=h+1;f+2<=n;f++){
                    c=w.substr(h,f-h);
                    if(!d.found(w.substr(f)))continue;
                    for(size_t a=1;a+2<=h;a++){
                        q=w.substr(0,a);
                        S ok=w.substr(a,h-a);
                        if(!d.found(ok)||!d.found(w.substr(a)))continue;
                        for(size_t g=f+1;g<n;g++){
                            z=w.substr(f,g-f);y=w.substr(g);
                            if(!d.found(c+y)||!d.found(c+z)||!d.found(qok+y)||!d.found(ok+y))continue;
                            if(!d.found(w.substr(0,g))||!d.found(w.substr(a,g-a)))continue;
                            for(size_t b=a+1;b<h;b++){
                                o=w.substr(a,b-a);k=w.substr(b,h-b);
                                add();
                            }
                        }
                    }
                }
            }
        }
        std::cout<<d.rev<<" retained "<<steps<<" complete "<<total<<std::endl;
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)return 2;
    Dictionary d(argv[1]);std::ifstream src(argv[2]);
    vector<S> rules;S w;
    while(src>>w){
        if(w.find_first_not_of("qokCdy")!=S::npos)throw std::invalid_argument(w);
        rules.push_back(w);
    }
    for(S req:{"qokCdy","qok","Cdy","dy","ok","okCdy","Cy","Cd","qoky","oky","qokCd","okCd"})
        if(std::find(rules.begin(),rules.end(),req)==rules.end())throw std::invalid_argument(req);
    std::ofstream out(argv[3]);out<<"reverse,values\n";
    for(int rev:{0,1}){d.orient(rev);Solver(d,rules,out).run();}
    return !out;
}
