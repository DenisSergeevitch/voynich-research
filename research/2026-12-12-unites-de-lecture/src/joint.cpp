// Exact local transfer, starting only from qok(ch+e)dy. V stands for
// the same value at both ch-e and e-ch. The separate ch and e elsewhere
// are independently variable in the compound model.
#include "dictionary.hpp"
namespace {
using namespace reading;
const S codes="qokCedyV";
struct Engine {
    const Dictionary& d;
    map<int,Freq> totals;
    std::ostream &out;
    std::unordered_map<S,vector<S>> suffix;
    Val t{};
    S &q=t[0],&o=t[1],&k=t[2],&c=t[3],&e=t[4],&a=t[5],&y=t[6],&v=t[7];
    const vector<S> terms={"Cdy","Co","Coky","Vd","Vdy","Vo","Vody","Vokey","Vy","dVdy",
                            "okCd","okCo","okVy","okedy","qody","qokVdy","qokVy","qokedy",
                            "qokey","yVdy","yVy"};
    explicit Engine(const Dictionary& dict,std::ostream& f):d(dict),out(f){}
    inline bool ok(const S&s)const{return d.found(s);}
    void register_key(int model){
        for(auto&w:terms){
            S s;
            for(auto u:w)s+=t[codes.find(u)];
            if(!ok(s))throw std::logic_error(w);
        }
        ++totals[model];
        out<<model<<","<<d.rev<<","<<id(t)<<"\n";
    }
    void bar(int model,const S&dy){
        // q,o,k,V,d,y and e are fixed. ch dy, ch o, ch ok y,
        // ok ch d, ok ch o are the remaining restrictions.
        S b=o+k;
        auto check=[&](){
            if(ok(c+o)&&ok(c+b+y)&&ok(b+c+a)&&ok(b+c+o)&&ok(c+dy))register_key(model);
        };
        if(model==0){c.clear();check();return;}
        if(model==1){c=v;check();return;}
        auto it=suffix.find(dy);
        if(it!=suffix.end())for(auto&z:it->second){c=z;check();}
    }
    void try_e(const S&A,const S&dy,int model){
        if(!ok(A+e+y)||!ok(A+e+dy))return;
        for(size_t i=1;i+2<=A.size();i++){
            q=A.substr(0,i);S b=A.substr(i);
            if(!ok(b+v+y)||!ok(b+e+dy))continue;
            for(size_t j=i+1;j<A.size();j++){
                o=A.substr(i,j-i);k=A.substr(j);
                if(!ok(q+o+dy)||!ok(v+o)||!ok(v+o+dy)||!ok(v+b+e+y))continue;
                bar(model,dy);
            }
        }
    }
    void run(){
        // Collect prefix options for ch+dy only where ch+dy is an entry.
        // Lazy materialisation after the v/d/y filter avoids huge indexes.
        vector<S> sorted,back;
        for(auto&s:d.lex){
            sorted.push_back(s);
            back.emplace_back(s.rbegin(),s.rend());
        }
        std::sort(sorted.begin(),sorted.end());std::sort(back.begin(),back.end());
        for(auto&s:sorted){
            size_t n=s.size();if(n<6)continue;
            for(size_t i=3;i+3<=n;i++){
                S tail=s.substr(i);
                if(!ok(tail))continue;
                S A=s.substr(0,i);
                for(size_t j=i+1;j+2<=n;j++){
                    v=s.substr(i,j-i);S dy=s.substr(j);
                    for(size_t h=j+1;h<n;h++){
                        a=s.substr(j,h-j);y=s.substr(h);
                        if(!ok(v+a)||!ok(v+y)||!ok(a+tail)||!ok(y+tail)||!ok(y+v+y)||!ok(A+v+y))continue;
                        e=v;try_e(A,dy,0);
                        e.clear();try_e(A,dy,1);
                        // Model 2 permits an independent V in either order.
                        auto [p,fresh]=suffix.try_emplace(dy);
                        if(fresh){
                            S r(dy.rbegin(),dy.rend());
                            auto it=std::upper_bound(back.begin(),back.end(),r);
                            for(;it!=back.end()&&!it->compare(0,r.size(),r);++it)
                                p->second.emplace_back(it->rbegin(),it->rend()-r.size());
                        }
                        if(p->second.empty())continue;
                        auto it=std::upper_bound(sorted.begin(),sorted.end(),A);
                        for(;it!=sorted.end()&&!it->compare(0,i,A);++it){
                            if(it->size()<=i+y.size()||it->compare(it->size()-y.size(),y.size(),y))continue;
                            e=it->substr(i,it->size()-i-y.size());try_e(A,dy,2);
                        }
                    }
                }
            }
        }
        for(int i=0;i<=2;i++)std::cout<<i<<" "<<d.rev<<" "<<totals[i]<<"\n";
    }
};
}
int main(int argc,char**argv){
    if(argc!=3)return 2;
    Dictionary d(argv[1]);std::ofstream out(argv[2]);
    out<<"model,reverse,values\n";
    for(int rev:{0,1}){d.orient(rev);Engine(d,out).run();}
    return !out;
}
