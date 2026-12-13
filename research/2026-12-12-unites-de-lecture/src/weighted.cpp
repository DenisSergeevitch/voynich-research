// All exact position budgets which force chedy and qokedy to be known.
// Those two words have the same three-term tail. Join on that tail before
// attempting any finer cuts. Values are unbounded nonempty strings.
#include "dictionary.hpp"
#include <limits>
namespace {
using namespace reading;
using Costs=std::array<int,3>;
using Edges=std::array<S,9>;
const S alph="qokCedyAB"; // A=qok, B=ok
const S anchors[]={"Cedy","qokedy"};
Costs operator+(Costs a,const Costs &b){for(int i=0;i<3;i++)a[i]+=b[i];return a;}
struct Test{
    vector<unsigned> tokens;
    Costs loss;
    S label;
};
struct Parameters{
    vector<Test> stage[6];
    Costs cutoff;
    explicit Parameters(const char *path){
        std::ifstream f(path);
        for(auto &b:cutoff)if(!(f>>b)||b<0||b>10000000)throw std::runtime_error("Bad threshold");
        S word;set<S> uniq;Costs tot{};
        while(f>>word){
            if(!uniq.insert(word).second || word.find_first_not_of("qokCedy")!=S::npos)
                throw std::runtime_error("Bad domain");
            Test t;t.label=word;
            for(int &b:t.loss)if(!(f>>b)||b<0||b>10000000)throw std::runtime_error("Bad weights");
            for(int j=0;j<3;j++){
                if(tot[j]>1000000000-t.loss[j])throw std::runtime_error("Cost overflow");
                tot[j]+=t.loss[j];
            }
            if(word==anchors[0]||word==anchors[1]){
                for(int i=0;i<3;i++)if(t.loss[i]<=cutoff[i])throw std::runtime_error("Anchor not guaranteed");
                continue;
            }
            // Compile a form into the first stage in which it is known.
            int stage_id=0;
            for(size_t i=0;i<word.size();){
                char c=word[i++];
                if(c=='q' && word.compare(i,2,"ok")==0){c='A';i+=2;}
                if(c=='o' && i<word.size() && word[i]=='k'){c='B';i++;}
                t.tokens.push_back(unsigned(alph.find(c)));
                if(c=='C')stage_id|=1;
                if(c=='A')stage_id|=2;
                if(c=='B'||c=='q')stage_id|=4;
                if(c=='o'||c=='k')stage_id|=8;
            }
            stage[std::min(stage_id,stage_id>=8?5:4)].push_back(t);
        }
        if(!f.eof() || !uniq.count(anchors[0]) || !uniq.count(anchors[1]))
            throw std::runtime_error("Incomplete weights");
        for(auto &v:stage)std::stable_sort(v.begin(),v.end(),[](const Test&a,const Test&b){return a.loss>b.loss;});
    }
    bool alive(const Costs &v)const{
        return v[0]<=cutoff[0] || v[1]<=cutoff[1] || v[2]<=cutoff[2];
    }
};
struct Stats {
    Freq split=0,kept=0,c=0,a=0,pairs=0,joined=0,b=0,k=0,out=0;
};
struct Prefix {
    S value;
    Costs z;
};
struct Engine{
    const Dictionary &d;
    const Parameters &p;
    std::ostream &out;
    Stats stats;
    Edges v;
    S s;
    Engine(const Dictionary &dict,const Parameters &params,std::ostream &file):d(dict),p(params),out(file){}
    Costs add(int k,Costs base={}){
        for(auto &g:p.stage[k]){
            s.clear();for(auto i:g.tokens)s+=v[i];
            if(!d.found(s)){
                base=base+g.loss;
                if(!p.alive(base))break;
            }
        }
        return base;
    }
    void finish(Costs z){
        const S &a=v[7];
        for(size_t h=1;h+2<=a.size();h++){
            v[0]=a.substr(0,h);v[8]=a.substr(h);
            Costs t=add(4,z);
            if(!p.alive(t))continue;
            ++stats.b;
            for(size_t i=h+1;i<a.size();i++){
                ++stats.k;
                v[1]=a.substr(h,i-h);
                v[2]=a.substr(i);
                Costs u=add(5,t);
                if(!p.alive(u))continue;
                // For a key that survives, add() has traversed every test.
                ++stats.out;
                out<<d.rev<<","<<id({v[0],v[1],v[2],v[3],v[4],v[5],v[6],"-"})
                    <<","<<u[0]<<","<<u[1]<<","<<u[2]<<"\n";
            }
        }
    }
    void cross(const vector<S>&heads, const S&tail){
        vector<Prefix> cs,as;
        for(size_t i=1;i+2<=tail.size();i++){
            v[4]=tail.substr(0,i);
            for(size_t j=i+1;j<tail.size();j++){
                ++stats.split;
                v[5]=tail.substr(i,j-i);v[6]=tail.substr(j);
                Costs f=add(0);
                if(!p.alive(f))continue;
                ++stats.kept;
                cs.clear();as.clear();
                for(auto &head:heads){
                    v[3]=head;
                    Costs c=add(1);
                    if(p.alive(f+c))cs.push_back({head,c});
                }
                if(cs.empty())continue;
                stats.c+=cs.size();
                for(auto &head:heads)if(head.size()>=3){
                    v[7]=head;
                    Costs a=add(2,f);
                    if(p.alive(a))as.push_back({head,a});
                }
                stats.a+=as.size();
                stats.pairs+=as.size()*cs.size();
                // A low-cost prefix may pair with many choices of ch.
                for(auto &a:as){
                    v[7]=a.value;
                    for(auto &c:cs){
                        Costs z=a.z+c.z;
                        if(!p.alive(z))continue;
                        ++stats.joined;
                        v[3]=c.value;
                        Costs joint=add(3,z);
                        if(p.alive(joint))finish(joint);
                    }
                }
            }
        }
    }
    void run(){
        vector<S> seq;
        size_t hi=0;
        for(const S &w:d.lex)if(w.size()>=4){
            seq.emplace_back(w.rbegin(),w.rend());
            hi=std::max(hi,w.size());
        }
        std::sort(seq.begin(),seq.end());
        // Each proper suffix of length n can start a tail; its possible
        // lexicon completions occupy exactly one run in the reversed list.
        vector<S> heads;
        for(size_t n=3;n+3<=hi;n++){
            size_t j=0;
            while(j<seq.size()){
                size_t i=j++;
                if(seq[i].size()<=n)continue;
                bool suitable=seq[i].size()>=n+3;
                while(j<seq.size()&&seq[i].compare(0,n,seq[j],0,n)==0){
                    suitable|=seq[j].size()>=n+3;++j;
                }
                if(!suitable)continue;
                heads.clear();
                for(size_t h=i;h<j;h++)heads.emplace_back(seq[h].rbegin(),seq[h].rend()-n);
                cross(heads,S(seq[i].rend()-n,seq[i].rend()));
            }
        }
    }
};
}
int main(int argc,char **args){
    if(argc!=5)throw std::runtime_error("weighted inventory.txt costs.txt keys.csv counters.csv");
    Dictionary dict(args[1]);
    Parameters p(args[2]);
    std::ofstream out(args[3]),counts(args[4]);
    out<<"reverse,values,frequent,sheet,all\n";
    counts<<"reverse,split,kept,c,a,pairs,joined,b,k,accepted\n";
    for(int rev:{0,1}){
        dict.orient(rev);
        Engine engine(dict,p,out);
        engine.run();
        const Stats &a=engine.stats;
        counts<<rev<<","<<a.split<<","<<a.kept<<","<<a.c<<","<<a.a<<","<<a.pairs<<","<<a.joined
              <<","<<a.b<<","<<a.k<<","<<a.out<<"\n";
        out.flush();counts.flush();
    }
    return !out||!counts;
}
