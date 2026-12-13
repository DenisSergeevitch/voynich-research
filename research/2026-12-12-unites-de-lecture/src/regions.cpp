// Satisfiability of multiple local seven-sign questions. No silent values.
// A complete key corresponds 1:1 to a six-cut partition of an entry at qokCedy.
// A failed membership test can clear precisely the queries requiring that word.
// Positive queries are retired as soon as a witness is found, per direction.
#include "dictionary.hpp"
namespace {
using namespace reading;
using Mask = __uint128_t;
const S anchor="qokCedy";
constexpr int split[]={3,4,5,6,1,2};
struct Check {
    S word;
    vector<pair<int,int>> units;
    Mask targets=0;
    bool fits(const Dictionary& d,const S& s,const int*pos,S& b)const{
        b.clear();
        for (auto [x,y]:units) b.append(s,pos[x],pos[y]-pos[x]);
        return d.found(b);
    }
    int make(const S& w){
        word=w;
        int last=-1;
        for(size_t x=0;x<w.size();){
            auto i=anchor.find(w[x]);
            if(i==S::npos)throw std::invalid_argument(w);
            size_t j=i+1;x++;
            while(x<w.size()&&j<7&&anchor[j]==w[x]){j++;x++;}
            units.emplace_back(int(i),int(j));
            for(int k=0;k<6;k++)if(split[k]==int(i)||split[k]==int(j))last=std::max(last,k);
        }
        return last+1;
    }
};
int first(Mask m){
    auto lo=static_cast<Code>(m);
    if(lo)return __builtin_ctzll(lo);
    return __builtin_ctzll(static_cast<Code>(m>>64))+64;
}
struct Scan {
    const Dictionary& d;
    Mask pending=0;
    vector<S> witness;
    std::array<vector<Check>,7> todo;
    std::array<Mask,7> done{};
    std::array<Code,7> counts{};
    int p[8]{};
    S word;
    void load(const char* path){
        std::ifstream in(path);int n=0;in>>n;
        if(n<=0||n>128)throw std::invalid_argument("expected 1..128 constraint sets");
        witness.resize(n);
        map<S,Mask> sets;
        for(int i=0;i<n;i++){
            Mask bit=Mask(1)<<i;
            int k=0;in>>k;
            if(!k)throw std::invalid_argument("empty question");
            bool fixed=false;
            for(int j=0;j<k;j++){
                S w;in>>w;
                if(w.empty())throw std::invalid_argument("absent term");
                if(w==anchor)fixed=true;
                else sets[w]|=bit;
            }
            if(!fixed)throw std::invalid_argument("missing anchor");
            pending|=bit;
        }
        for(auto const& [w,m]:sets){
            Check q;q.targets=m;
            int z=q.make(w);
            todo[z].push_back(std::move(q));
        }
        Mask left=pending;
        for(int z=6;z>=0;z--){
            Mask f=0;
            for(auto const& q:todo[z])f|=q.targets;
            done[z]=left&f;
            left&=~f;
            std::sort(todo[z].begin(),todo[z].end(),[](const Check&a,const Check&b){
                int x=pop(Code(a.targets))+pop(Code(a.targets>>64));
                int y=pop(Code(b.targets))+pop(Code(b.targets>>64));
                return x!=y?x>y:a.word<b.word;
            });
        }
        done[0]|=left;
    }
    void record(Mask m,const S&s,int z){
        int b[8]{};
        for(int i=0;i<z;i++)b[split[i]]=p[split[i]];
        b[7]=p[7];
        for(int j=1;j<=6;j++)if(!b[j])b[j]=b[j-1]+1;
        Val t{};
        for(int j=0;j<7;j++){
            if(b[j]>=b[j+1])throw std::logic_error("incomplete cut");
            t[j]=s.substr(b[j],b[j+1]-b[j]);
        }
        S text=id(t);
        while(m){
            witness[first(m)]=text;
            m&=m-1;
        }
    }
    void search(const S&s,int z,Mask active){
        counts[z]++;
        for(const Check&f:todo[z]){
            if((active&f.targets)&&!f.fits(d,s,p,word)){
                active&=~f.targets;
                if(!active)return;
            }
        }
        if(active&done[z]){
            record(active&done[z],s,z);
            pending&=~(active&done[z]);active&=pending;
            if(!active)return;
        }
        if(z==6)throw std::logic_error("unfinished");
        int pos=split[z];
        // The order is 3,4,5,6,1,2. Leave one letter to each unfilled sign.
        int lo=(pos==3)?3:p[pos-1]+1;
        int hi=(pos>=3)?p[7]-(7-pos):p[3]-(3-pos);
        for(p[pos]=lo;p[pos]<=hi;p[pos]++){
            search(s,z+1,active);
            active&=pending;
            if(!active)break;
        }
    }
    explicit Scan(const Dictionary& dict):d(dict){}
    void scan(const char* param,std::ostream& out,std::ostream&log){
        load(param);
        for(auto w:d.words){
            if(!pending)break;
            if(w.size()<7)continue;
            if(d.rev)std::reverse(w.begin(),w.end());
            p[7]=int(w.size());search(w,0,pending);
        }
        for(size_t i=0;i<witness.size();i++)
            out<<d.rev<<","<<i<<","<<witness[i]<<"\n";
        for(int i=0;i<=6;i++)log<<d.rev<<","<<i<<","<<counts[i]<<"\n";
    }
};
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    Dictionary d(argv[1]);std::ofstream out(argv[3]),log(argv[4]);
    out<<"reverse,query,witness\n";log<<"reverse,depth,nodes\n";
    for(int rev:{0,1}){
        d.orient(rev);Scan(d).scan(argv[2],out,log);
    }
    return !out||!log;
}
