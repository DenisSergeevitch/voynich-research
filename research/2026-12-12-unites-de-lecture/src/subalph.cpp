// Exact feasibility with positive, unbounded strings. Each problem is a
// set of complete words. Return one verified solution or exhaust all cuts.
#include "dictionary.hpp"
#include <numeric>
namespace {
using namespace reading;
const S symbols="qokCedy";
using Count=std::uint64_t;
using It=vector<S>::const_iterator;
struct Index {
    Dictionary& dict;
    vector<S> by_length,forward,reverse;
    explicit Index(Dictionary&d):dict(d){}
    void init(int rev){
        dict.orient(rev);
        forward.assign(dict.lex.begin(),dict.lex.end());
        std::sort(forward.begin(),forward.end());
        by_length=forward;
        std::sort(by_length.begin(),by_length.end(),[](const S&a,const S&b){
            return a.size()!=b.size()?a.size()<b.size():a<b;
        });
        reverse.clear();
        for(auto &w:forward)reverse.emplace_back(w.rbegin(),w.rend());
        std::sort(reverse.begin(),reverse.end());
    }
    static pair<It,It> span(const vector<S>&words,const S&prefix){
        if(prefix.empty())return {words.begin(),words.end()};
        return {std::lower_bound(words.begin(),words.end(),prefix),
                std::lower_bound(words.begin(),words.end(),prefix+"{")};
    }
};
struct Solver {
    const Index &ix;
    const vector<S> &words;
    S anchor;
    char extra=0;
    Val t{};
    vector<S> ready[8],rest;
    Count visits=0,options=0,checks=0;
    explicit Solver(const Index& index,const vector<S>&w):ix(index),words(w){
        set<char> all;
        long best=-1;
        for(auto &s:w){
            if(s.empty()||s.find_first_not_of(symbols)!=S::npos)throw std::invalid_argument("unknown sign");
            all.insert(s.begin(),s.end());
        }
        for(auto &a:w){
            if(set<char>(a.begin(),a.end()).size()!=a.size())continue;
            long score=1000000L*long(a.size());
            for(auto &s:w)if(s!=a&&s.find_first_not_of(a)==S::npos){
                size_t last=0;
                for(char c:s)last=std::max(last,a.find(c));
                score+=long(1)<<(2*(a.size()-last));
            }
            if(score>best){anchor=a;best=score;}
        }
        if(anchor.empty()||all.size()>anchor.size()+1)throw std::invalid_argument("no sufficient anchor");
        for(auto u:all)if(anchor.find(u)==S::npos)extra=u;
        for(auto &s:w)if(s!=anchor){
            if(s.find(extra)!=S::npos){rest.push_back(s);continue;}
            size_t last=0;
            for(char u:s)last=std::max(last,anchor.find(u));
            ready[last].push_back(s);
        }
        if(extra&&!std::any_of(rest.begin(),rest.end(),[&](auto &w0){
            return std::count(w0.begin(),w0.end(),extra)==1;}))throw std::invalid_argument("need template");
    }
    S render(const S&s)const{
        S v;for(char c:s)v+=t[symbols.find(c)];return v;
    }
    bool accept(const vector<S>&v){
        for(auto &w:v){
            ++checks;
            if(!ix.dict.found(render(w)))return false;
        }
        return true;
    }
    bool finish(){
        if(!extra)return true;
        // Choose a shortest prefix/suffix range, and enumerate every
        // legal image for the only as yet unconstrained symbol.
        pair<It,It> range;bool back=false;
        auto low=ix.forward.size()+1;
        S prefix,suffix;
        for(auto &w:rest){
            if(std::count(w.begin(),w.end(),extra)!=1)continue;
            auto j=w.find(extra);
            S a=render(w.substr(0,j)),b=render(w.substr(j+1));
            for(int d:{0,1}){
                auto p=d?Index::span(ix.reverse,S(b.rbegin(),b.rend())):Index::span(ix.forward,a);
                if(size_t(p.second-p.first)<low){
                    low=size_t(p.second-p.first);
                    range=p;back=bool(d);prefix=a;suffix=b;
                    if(!low)return false;
                }
            }
        }
        if(low>ix.forward.size())throw std::logic_error("no domain");
        for(auto it=range.first;it!=range.second;it++){
            const S&str=*it;
            if(str.size()<=prefix.size()+suffix.size())continue;
            S w=back?S(str.rbegin(),str.rend()):str;
            if(w.compare(0,prefix.size(),prefix)||w.compare(w.size()-suffix.size(),suffix.size(),suffix))continue;
            ++options;
            t[symbols.find(extra)]=w.substr(prefix.size(),w.size()-prefix.size()-suffix.size());
            if(accept(rest))return true;
        }
        t[symbols.find(extra)].clear();return false;
    }
    bool split(const S&s,size_t start,size_t level){
        const size_t need=anchor.size()-level-1;
        size_t end=s.size()-need;
        for(size_t h=need?start+1:end;h<=end;h++){
            t[symbols.find(anchor[level])]=s.substr(start,h-start);
            ++visits;
            if(!accept(ready[level]))continue;
            if(need?split(s,h,level+1):finish())return true;
        }
        return false;
    }
    bool solve(){
        for(auto &s:ix.by_length){
            if(s.size()>=anchor.size()&&split(s,0,0)){
                if(!accept(words))throw std::logic_error("wrong witness");
                return true;
            }
        }
        t=Val{};return false;
    }
};
}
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
