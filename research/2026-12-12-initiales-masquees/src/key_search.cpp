// Codes in stdin are consecutive integers in training lines only.
// No test text or truth is read. Changes of alphabet are already encoded.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr int A=22;
using Scores=array<double,A>;
struct Random {
    mt19937_64 g;
    explicit Random(uint64_t seed):g(seed){}
    double u(){return (g()>>11)*0x1.0p-53;}
    int draw(int n){return int(g()%n);}
    void mix(vector<int>& order){
        for(int i=int(order.size())-1;i>0;--i) swap(order[i],order[draw(i+1)]);
    }
    int sample(const Scores& weights,double total) {
        double r=u()*total;
        for(int b=0;b<A;++b) if((r-=weights[b])<0)return b;
        return A-1;
    }
};
struct Model{
    Scores prior;
    array<vector<float>,6> lp;
    explicit Model(const char* path){
        ifstream in(path,ios::binary);
        if(!in.read(reinterpret_cast<char*>(prior.data()),sizeof(double)*A))
            throw runtime_error("bad prior");
        int width=A;
        for(int n=2;n<=5;++n){
            width*=A;
            lp[n].resize(width);
            if(!in.read(reinterpret_cast<char*>(lp[n].data()),sizeof(float)*width))
                throw runtime_error("bad LM");
        }
        if(in.peek()!=EOF) throw runtime_error("unexpected trailing data");
    }
};
struct Delta{int win,coef;};
struct Windows{
    vector<vector<Delta>> touched;
    vector<int> code;
    const vector<float>& lp;
    Windows(int width,const vector<vector<int>>& lines,int ns,const vector<float>& table):
        touched(ns),lp(table){
        for(const auto& row:lines){
            for(int i=0;i+width<=int(row.size());++i){
                int id=int(code.size()),coef=1;
                code.push_back(0);
                for(int j=width-1;j>=0;--j){
                    auto& list=touched[row[i+j]];
                    if(!list.empty() && list.back().win==id)list.back().coef+=coef;
                    else list.push_back({id,coef});
                    coef*=A;
                }
            }
        }
        if(code.empty()) throw runtime_error("no usable context");
    }
    void init(const vector<int>& key){
        fill(code.begin(),code.end(),0);
        for(int s=0;s<int(key.size());++s)
            for(auto d:touched[s])code[d.win]+=key[s]*d.coef;
    }
    void scores(int s,int a,Scores& sc) const {
        sc.fill(0.);
        for(auto d:touched[s]){
            int id=code[d.win]-a*d.coef;
            for(int b=0;b<A;++b)sc[b]+=lp[id+b*d.coef];
        }
    }
    void apply(int s,int delta){
        if(!delta)return;
        for(auto d:touched[s])code[d.win]+=delta*d.coef;
    }
    double move(int s,int delta){
        double r=0.;
        for(auto d:touched[s]){
            int& k=code[d.win];
            r-=lp[k];
            k+=delta*d.coef;
            r+=lp[k];
        }
        return r;
    }
    double total()const{
        double v=0.;
        for(int i:code)v+=lp[i];
        return v;
    }
};
struct Problem{
    vector<vector<int>> lines;
    int n=0,ns=0;
    vector<int> freq;
    Scores counts{};
    vector<vector<double>> cost;
    vector<int> key;
    Problem(const Model& m,double lambda){
        string line;
        while(getline(cin,line)){
            istringstream in(line);
            int s;
            vector<int> row;
            while(in>>s){
                if(s<0 || s>=1024)throw runtime_error("bad symbol");
                ns=max(ns,s+1);
                ++n;
                row.push_back(s);
            }
            if(!row.empty())lines.push_back(std::move(row));
        }
        if(ns<2 || n<5)throw runtime_error("empty dataset");
        freq.resize(ns);
        for(auto& row:lines) for(int id:row)++freq[id];
        for(int f:freq)if(!f)throw runtime_error("nonconsecutive IDs");
        cost.assign(A,vector<double>(n+1,0));
        for(int b=0;b<A;++b)
            for(int i=1;i<=n;++i)
                cost[b][i]=lambda*i*log2(double(i)/(n*m.prior[b]));
        key.resize(ns);
    }
    double penalty() const{
        double p=0.;
        for(int b=0;b<A;++b)p+=cost[b][int(counts[b])];
        return p;
    }
    void update(Windows& w,int s,Random& rng,double temp){
        Scores sc;
        int a=key[s],m=freq[s];
        w.scores(s,a,sc);
        counts[a]-=m;
        for(int b=0;b<A;++b)sc[b]-=cost[b][int(counts[b])+m]-cost[b][int(counts[b])];
        auto top=max_element(sc.begin(),sc.end());
        int z=int(top-sc.begin());
        if(temp>0){
            double sum=0.,mx=*top;
            for(double& v:sc)sum+=v=exp2((v-mx)/temp);
            z=rng.sample(sc,sum);
        }
        counts[z]+=m;
        key[s]=z;
        w.apply(s,z-a);
    }
    void exchange(Windows& w,int s,int t,Random& rng,double temp){
        int a=key[s],b=key[t];
        if(a==b)return;
        int x=int(counts[a]),y=int(counts[b]),d=freq[t]-freq[s];
        double gain=cost[a][x]+cost[b][y]-cost[a][x+d]-cost[b][y-d];
        gain+=w.move(s,b-a);
        gain+=w.move(t,a-b);
        if(gain>1e-8 || (temp>0 && rng.u()<exp2(gain/temp))){
            swap(key[s],key[t]);
            counts[a]+=d;
            counts[b]-=d;
        }else{
            w.apply(t,b-a);
            w.apply(s,a-b);
        }
    }
    void stage(Windows& w,int sweeps,double t0,double t1,Random& rng){
        if(sweeps<=0)return;
        w.init(key);
        vector<int> order(ns);
        iota(order.begin(),order.end(),0);
        double record=w.total()-penalty();
        vector<int> best=key;
        for(int it=0;it<sweeps;++it){
            double temp=it>=sweeps-3?0.:t0*pow(t1/t0,double(it)/max(1,sweeps-4));
            rng.mix(order);
            for(int s:order){
                update(w,s,rng,temp);
                exchange(w,s,rng.draw(ns),rng,temp);
            }
            double objective=w.total()-penalty();
            if(objective>record){best=key;record=objective;}
        }
        key=best;
        counts.fill(0);
        for(int s=0;s<ns;++s)counts[key[s]]+=freq[s];
        w.init(key);
        if(abs(w.total()-penalty()-record)>1e-5)throw runtime_error("score drift");
    }
};
int main(int argc,char** argv){
    if(argc!=9){
        cerr<<"key_search lm seed restarts penalty sweeps2 sweeps3 sweeps4 sweeps5\n";
        return 2;
    }
    Model model(argv[1]);
    uint64_t seed=stoull(argv[2]);
    int starts=stoi(argv[3]);
    Problem p(model,stod(argv[4]));
    vector<Windows> windows;
    for(int n=2;n<=5;++n)windows.emplace_back(n,p.lines,p.ns,model.lp[n]);
    for(int r=0;r<starts;++r){
        Random rng(seed+r*10007ULL);
        p.counts.fill(0);
        for(int j=0;j<p.ns;++j){
            p.key[j]=rng.sample(model.prior,1.);
            p.counts[p.key[j]]+=p.freq[j];
        }
        double scale=double(p.n)/(p.ns*120.);
        for(int step=0;step<4;++step){
            double start=step==0?72.:step==1?40.:step==2?24.:12.;
            p.stage(windows[step],stoi(argv[5+step]),start*scale,0.8*scale,rng);
        }
        auto& w=windows.back();
        w.init(p.key);
        double core=w.total();
        cout<<setprecision(16)<<r<<" "<<w.code.size()<<" "<<core<<" "<<core-p.penalty();
        for(int v:p.key)cout<<" "<<v;
        cout<<"\n";
    }
}
