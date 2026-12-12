// Exact finite inventory filtering using the obligatory O–K/T–Y triple.
#include "dictionary.hpp"

namespace {
using namespace reading;
using Extensions=std::unordered_map<S,vector<const S*>>;
struct Split {
    S label;
    set<S> core,full,probe;
    // core: [Q?] A v D Y, full also A v Y, probe also Q A v Y
    void add(const S&v,bool no_q,bool with_q){
        core.insert(v);
        if(no_q)full.insert(v);
        if(with_q)probe.insert(v);
    }
};
struct Stats {
    Freq grid=0,bar=0,ch=0,read=0,l=0,pair=0,joint=0,strict=0,strict_l=0;
};
struct Count {
    const Dictionary& dict;
    std::ostream& output;
    Extensions cuts,suffix;
    map<int,Stats> scores;
    std::unordered_map<S,vector<S>> cache_c,cache_l;
    explicit Count(const Dictionary& v,std::ostream&f):dict(v),output(f){}
    vector<S> new_c(const Val&v){
        const auto &[q,o,k,t,e,b,d,y]=v;
        S front=q+o+k,tail=d+y;
        vector<S> out;
        auto it=cuts.find(front);
        if(it==cuts.end())return out;
        for(auto p:it->second){
            const S &s=*p;
            if(s.size()<=tail.size()||s.compare(s.size()-tail.size(),tail.size(),tail)!=0)continue;
            S c=s.substr(0,s.size()-tail.size());
            if(dict.found(c+e+k+y) && dict.found(c+e+y) && dict.found(c+e+tail) &&
               dict.found(c+b+tail) && dict.found(c+b+y))
                out.push_back(c);
        }
        return out;
    }
    vector<S> new_l(const Val&v){
        const auto &[q,o,k,t,e,b,d,y]=v;
        S end=k+b+d+y;
        vector<S> out;
        auto it=suffix.find(end);
        if(it==suffix.end())return out;
        for(auto p:it->second){
            const S &s=*p;
            if(s.size()<=o.size()||s.compare(0,o.size(),o)!=0)continue;
            if(dict.found(q+s)&&dict.found(d+s)&&dict.found(q+o+k+s))
                out.push_back(s.substr(o.size()));
        }
        return out;
    }
    void assess(const Val&v){
        const auto &[q,o,k,t,e,b,d,y]=v;
        Stats& st=scores[sign_tag(v)];++st.grid;
        // 4 omitted cells of the old 16-grid + the 5 frequent extensions.
        if(dict.found(o+k+e+y)&&dict.found(o+t+e+y)&&dict.found(q+o+t+e+y)&&dict.found(q+o+t+b+y))
            ++st.bar;
        auto cs=new_c(v);
        auto ls=new_l(v);
        st.ch+=!cs.empty();
        st.l+=!ls.empty();
        bool both=false,joined=false,co=false,hard=false,extended=false;
        for(const S&c:cs){
            bool present=dict.found(c+e+o+d+y);
            hard|=present;
            for(const S&l:ls){
                both=true;
                if(!dict.found(c+o+l)||!dict.found(c+e+o+l)||
                   !dict.found(l+c+e+d+y)||!dict.found(l+c+e+y)) continue;
                joined=true;
                co|=present;
                // Every surviving C is also a valid S when mergers are allowed.
                // Keep every (v,c,l) for a full check including *all* S.
                extended|=(c!=l);
                output<<dict.rev<<","<<id(v)<<","<<c<<","<<l<<","<<int(present)<<"\n";
            }
        }
        st.read+=both;
        st.pair+=joined;
        st.joint+=extended;
        st.strict+=hard;
        st.strict_l+=co;
    }
    void run(std::ostream&log){
        // Both-sided cuts are indexed separately to avoid prefix guesses.
        for(auto &w:dict.lex)for(size_t j=1;j<w.size();j++){
            if(j>=3&&w.size()-j>=3){
                auto it=dict.lex.find(w.substr(j));
                if(it!=dict.lex.end())cuts[w.substr(0,j)].push_back(&*it);
            }
            if(j>=2 && w.size()-j>=4){
                auto it=dict.lex.find(w.substr(0,j));
                if(it!=dict.lex.end())suffix[w.substr(j)].push_back(&*it);
            }
        }
        map<S,vector<const S*>> wanted;
        for(auto&w:dict.lex)for(size_t j=1;j+5<=w.size();j++){
            auto it=dict.lex.find(w.substr(j));
            if(it!=dict.lex.end())wanted[w.substr(0,j)].push_back(&*it);
        }
        for(auto &[q,words]:wanted){
            map<pair<S,S>,map<S,Split>> split;
            // Every p is A v D Y.  A=O K or O T with length >= 2.
            // Q A v D Y is in the dictionary by construction.
            for(auto p:words){
                auto&s=*p;
                for(size_t stop=3;stop+2<=s.size();stop++){
                    if(!dict.found(s.substr(stop)))continue;
                    for(size_t j=stop+1;j<s.size();j++){
                        S y=s.substr(j),d=s.substr(stop,j-stop);
                        for(size_t z=2;z<stop;z++){
                            S a=s.substr(0,z);
                            if(!dict.found(a+y)||!dict.found(q+a+y))continue;
                            S v=s.substr(z,stop-z);
                            auto &g=split[{d,y}][a];
                            g.add(v,dict.found(a+v+y),dict.found(q+a+v+y));
                        }
                    }
                }
            }
            for(auto &[dy,ls]:split){
                const auto &[d,y]=dy;
                for(auto &[a,x]:ls){
                    if(x.probe.empty()||x.full.empty())continue;
                    for(auto &[r,z]:ls){
                        if(a[0]!=r[0]||z.full.empty())continue;
                        for(auto&e:x.probe)if(z.core.count(e)){
                            for(auto &b:x.full)if(z.full.count(b)&&x.probe.count(b)){
                                for(size_t i=1;i<std::min(a.size(),r.size())&&a[i-1]==r[i-1];i++)
                                    assess({q,a.substr(0,i),a.substr(i),r.substr(i),e,b,d,y});
                            }
                        }
                    }
                }
            }
        }
        for(auto &[k,n]:scores){
            log<<dict.rev<<","<<k<<","<<n.grid<<","<<n.bar<<","<<n.ch<<","<<n.strict<<","<<n.l<<","<<n.read
               <<","<<n.pair<<","<<n.strict_l<<","<<n.joint<<"\n";
        }
        log.flush();output.flush();
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)throw std::runtime_error("frequent lexicon.txt numbers.csv passing.csv");
    Dictionary dict(argv[1]);
    std::ofstream summary(argv[2]),out(argv[3]);
    summary<<"reverse,tag,grid,full_16,ch,strict_ch,l,both,joint,strict_joint,C_neq_l\n";
    out<<"reverse,key,C,l,strict\n";
    for(int r=0;r<2;r++){
        dict.orient(r);
        Count solve(dict,out);
        solve.run(summary);
        std::cout<<"orientation "<<r<<" done"<<std::endl;
    }
    return (!out || !summary);
}
