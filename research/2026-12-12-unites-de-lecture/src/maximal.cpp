// Find inclusion-maximal simultaneously matched sets, per panel, with
// exact positive certificates. Drop a subtree only if every panel is already
// covered by an existing witness, even on the optimistic current bit mask.
#include "cuts.hpp"
namespace {
using namespace local_cuts;
using Set=std::uint32_t;
struct Panel {
    vector<int> indexes;
    vector<unsigned char> seen;
    map<Set,S> examples;
    void mark(Set m) {
        if(seen[m])return;
        seen[m]=1;
        for(Set r=m;r;r&=r-1)mark(m^(r&-r));
    }
    void add(Set m,const S& table){
        if(seen[m])return;
        mark(m);
        for(auto it=examples.begin();it!=examples.end();){
            if((it->first&m)==it->first)it=examples.erase(it);else ++it;
        }
        examples.emplace(m,table);
    }
    void init(){
        if(indexes.size()>22)throw std::invalid_argument("mask too wide");
        seen.assign(size_t(1)<<indexes.size(),0);
    }
    Set project(Code m)const{
        Set r=0;
        for(size_t i=0;i<indexes.size();i++)r|=((m>>indexes[i])&1)<<i;
        return r;
    }
};
struct Pair {
    const Dictionary& d;
    Panel panels[2];
    vector<Check> steps[7];
    int p[8]{},size[7]{};
    Code nodes[7]{},all=0;
    S scratch;
    explicit Pair(const Dictionary& dict):d(dict){}
    void setup(const char *path,int bits){
        std::ifstream q(path);
        map<S,int> ids;
        for(auto& panel:panels){
            int n=0;q>>n;if(n<1)throw std::runtime_error("bad size");
            for(int j=0;j<n;j++){
                S w;q>>w;
                if(w.empty()||w==anchor)throw std::runtime_error("bad term");
                int k=int(ids.size());
                if(k>60)throw std::runtime_error("too many terms");
                int t=ids.emplace(w,k).first->second;
                panel.indexes.push_back(t);
            }
            panel.init();
        }
        for(auto&[w,j]:ids){
            Check test;test.targets=Code(1)<<j;all|=Code(test.targets);
            int z=test.make(w);steps[z].push_back(test);
        }
        for(int j=0;j<7;j++)size[j]=!(bits>>j&1);
    }
    void search(const S&s,int z,Code m){
        nodes[z]++;
        for(auto& test:steps[z]){
            if(!test.fits(d,s,p,scratch))m&=~Code(test.targets);
        }
        Set u=panels[0].project(m),v=panels[1].project(m);
        if(panels[0].seen[u]&&panels[1].seen[v])return;
        if(z==6){
            Val val{};
            for(int j=0;j<7;j++)val[j]=s.substr(p[j],p[j+1]-p[j]);
            S k=id(val);
            panels[0].add(u,k);panels[1].add(v,k);return;
        }
        int j=split[z];
        // z=0 and j=3 selects the total qok, none of q,o,k may be silent here.
        int lo=j==3?3:p[j-1]+size[j-1];
        int hi=j>=3?p[7]:p[3];
        for(int k=j;k<(j>=3?7:3);k++)hi-=size[k];
        if(!size[j-1])hi=std::min(hi,lo);
        for(p[j]=lo;p[j]<=hi;p[j]++)search(s,z+1,m);
    }
    void run(int bits,std::ostream&f,std::ostream&log){
        if(bits!=0&&bits!=8&&bits!=16)throw std::invalid_argument("silent bit unsupported");
        for(auto s:d.words){
            if(s.size()<size_t(7-pop(bits)))continue;
            if(d.rev)std::reverse(s.begin(),s.end());
            p[7]=int(s.size());search(s,0,all);
        }
        for(int j=0;j<2;j++)
            for(auto&[m,k]:panels[j].examples)f<<bits<<","<<d.rev<<","<<j<<","<<m<<","<<k<<"\n";
        for(int k=0;k<7;k++)log<<bits<<","<<d.rev<<","<<k<<","<<nodes[k]<<"\n";
    }
};
}
int main(int argc,char**argv){
    if(argc!=5)return 2;
    Dictionary d(argv[1]);std::ofstream f(argv[3]),log(argv[4]);
    f<<"silent,reverse,panel,hit,example\n";
    log<<"silent,reverse,depth,count\n";
    for(int rev:{0,1}){
        d.orient(rev);
        for(int bits:{0,8,16}){
            Pair e(d);e.setup(argv[2],bits);e.run(bits,f,log);
            f.flush();log.flush();
        }
    }
    return !log||!f;
}
