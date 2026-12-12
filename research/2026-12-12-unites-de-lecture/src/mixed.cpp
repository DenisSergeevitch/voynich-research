// Line-bounded variable-output key search. Only fitting IDs enter this executable.
#include "initializer.hpp"
#include <limits>
#include <utility>

namespace Unites {
constexpr int MAXORDER=5;
constexpr int NEG=-1;
constexpr double INF=1e20;
using Counts=array<int,A>;
struct V {int n=0; array<int,3> letters{};};
struct Metrics {
    Counts count{};
    int out=0, zeros=0, extra=0, empty_types=0, long_types=0;
    void add(const V& v,int f,int sign) {
        out+=sign*f*v.n;
        for(int i=0;i<v.n;i++) count[v.letters[i]]+=sign*f;
        if(!v.n){zeros+=sign*f;empty_types+=sign;}
        if(v.n>1){extra+=sign*f*(v.n-1);long_types+=sign;}
    }
};
struct Prefix{int context=0,seen=0;};
struct Slice{Prefix before; int begin,end;};

struct Mixed {
    const Model& m;
    const Problem& p;
    vector<V> values;
    vector<int> cur, order;
    vector<vector<int>> by_sign;
    vector<int> symbols,events;
    vector<Slice> touched;
    Metrics stats;
    array<int,6> power{};
    array<double,A> first{};
    int width=5;
    double kl=2.,null_cost=4.15,extra_credit=1.75,type_cost=7.;
    int nz_cap=3,nx_cap=6;
    double null_fraction=.20,expansion_fraction=.22;
    struct Candidate{double cost=INF; vector<int> key;};
    Mixed(const Model& mdl,const Problem& prob,const string& vocab):m(mdl),p(prob) {
        power[0]=1;
        for(int i=1;i<=MAXORDER;i++) power[i]=power[i-1]*A;
        for(int b=0;b<A;b++){
            first[b]=-log2(m.prior[b]);
            values.push_back({1,{b,0,0}});
        }
        values.push_back(V{});
        ifstream f(vocab);
        if(!f)throw runtime_error("no vocabulary");
        string line;
        while(getline(f,line)){
            V v;
            istringstream row(line);
            int i;
            while(row>>i) {
                if(i<0 || i>=A || v.n>=3)throw runtime_error("bad expansion");
                v.letters[v.n++]=i;
            }
            if(v.n<2)throw runtime_error("missing expansion");
            values.push_back(v);
        }
        by_sign.resize(p.ns);
        for(int j=0;j<int(p.lines.size());j++) {
            for(int s:p.lines[j]) if(by_sign[s].empty()||by_sign[s].back()!=j)by_sign[s].push_back(j);
        }
        order.resize(p.ns);
        iota(order.begin(),order.end(),0);
    }
    void load(const vector<int>& key){
        if(int(key.size())!=p.ns)throw runtime_error("key length");
        cur=key;
        stats=Metrics{};
        for(int i=0;i<p.ns;i++)stats.add(values.at(key[i]),p.freq[i],1);
    }
    double penalty(const Metrics& s) const {
        if(s.out<=0 || s.empty_types>nz_cap || s.long_types>nx_cap ||
           s.zeros>p.n*null_fraction || s.extra>p.n*expansion_fraction) return INF;
        double pen=0.;
        for(int i=0;i<A;i++)if(s.count[i])
            pen+=s.count[i]*log2(s.count[i]/(s.out*m.prior[i]));
        return pen*kl+s.zeros*null_cost-s.extra*extra_credit+type_cost*(s.empty_types+s.long_types);
    }
    inline double emit(Prefix& q,int b) const{
        int code=q.context*A+b;
        double r=q.seen?-double(m.lp[q.seen+1][code]):first[b];
        q.context=code%power[width-1];
        q.seen=min(width-1,q.seen+1);
        return r;
    }
    inline double append(Prefix& q,const V& v)const{
        double score=0.;
        for(int i=0;i<v.n;i++)score+=emit(q,v.letters[i]);
        return score;
    }
    double letters()const{
        double sum=0.;
        for(const auto& line:p.lines){
            Prefix q;
            for(int s:line)sum+=append(q,values[cur[s]]);
        }
        return sum;
    }
    double total()const{return letters()+penalty(stats);}
    // Split each row at gaps of at least width-1 fixed output letters. After these
    // letters the conditional distribution no longer depends on the chosen value.
    void collect(int s) {
        int k=width-1;
        touched.clear();
        events.clear();
        for(int j:by_sign[s]){
            symbols.clear();
            for(int a:p.lines[j]){
                if(a==s) {symbols.push_back(NEG); continue;}
                const V& v=values[cur[a]];
                for(int i=0;i<v.n;i++)symbols.push_back(v.letters[i]);
            }
            int begin=-1,last=-1,len=int(symbols.size());
            auto close=[&](){
                int end=min(len,last+k+1);
                Prefix q;
                for(int i=max(0,begin-k);i<begin;i++){
                    if(symbols[i]<0)throw runtime_error("dependent prefix");
                    q.context=q.context*A+symbols[i]; ++q.seen;
                }
                int firstevent=int(events.size());
                events.insert(events.end(),symbols.begin()+begin,symbols.begin()+end);
                touched.push_back({q,firstevent,int(events.size())});
            };
            for(int i=0;i<len;++i)if(symbols[i]==NEG){
                if(begin==-1)begin=i;
                else if(i>last+k){close();begin=i;}
                last=i;
            }
            if(begin!=-1)close();
        }
    }
    double local(int z) const {
        const V& v=values[z];
        double result=0;
        for(const Slice& t:touched) {
            Prefix q=t.before;
            for(int j=t.begin;j<t.end;j++)
                result+=events[j]<0?append(q,v):emit(q,events[j]);
        }
        return result;
    }
    double update(int s,int last,double temp,Random& rng,bool check=false) {
        collect(s);
        int old=cur[s];
        int f=p.freq[s];
        double before=check?letters():0.,baseline=local(old)+penalty(stats);
        stats.add(values[old],f,-1);
        vector<double> arr(last,INF);
        int best=-1;
        for(int z=0;z<last;z++){
            Metrics trial=stats;
            trial.add(values[z],f,1);
            double cost=penalty(trial);
            if(cost>=INF) continue;
            arr[z]=local(z)+cost;
            if(check){
                cur[s]=z;
                if(abs(letters()-before-(arr[z]-cost-local(old)))>1e-6)
                    throw runtime_error("incorrect slice delta");
                cur[s]=old;
            }
            if(best<0 || arr[z]<arr[best]-1.e-8)best=z;
        }
        if(best<0)throw runtime_error("all trials invalid");
        if(temp>0.){
            double den=0.,minval=arr[best];
            for(double v:arr)den+=exp2((minval-v)/temp);
            double r=rng.u()*den;
            for(int j=0;j<last;j++)if((r-=exp2((minval-arr[j])/temp))<0){best=j;break;}
        }
        cur[s]=best;
        stats.add(values[best],f,1);
        return arr[best]-baseline;
    }
    void stage(int sweeps,int last,double temp0,Random& rng,bool check=false) {
        Candidate champion{total(),cur};
        double old=champion.cost;
        for(int round=0;round<sweeps;++round){
            double temp=round>=sweeps-3?0.:temp0*pow(.65/temp0,double(round)/max(1,sweeps-4));
            rng.mix(order);
            vector<int> before=cur;
            for(int s:order) old+=update(s,last,temp,rng,check&&round==0);
            double fresh=total();
            if(abs(old-fresh)>1e-5)throw runtime_error("delta drift");
            old=fresh;
            if(fresh<champion.cost-1.e-8)champion={fresh,cur};
            if(temp==0.&&cur==before)break;
        }
        load(champion.key);
    }
    void print(int r,const char* stage)const {
        cout<<setprecision(16)<<r<<" "<<stage<<" "<<total()<<" "<<letters()<<" "<<penalty(stats);
        for(int k:cur)cout<<" "<<k;
        cout<<'\n';
    }
};
}
int main(int argc,char** argv) {
    if(argc!=11) {
        cerr<<"mixed model vocab seed starts empty_penalty extra_credit type_cost null_sweeps expanded_sweeps check\n";
        return 2;
    }
    Model model(argv[1]);
    unsigned long long seed=stoull(argv[3]);
    int starts=stoi(argv[4]);
    Problem p(model,2.0);
    Unites::Mixed z(model,p,argv[2]);
    z.null_cost=stod(argv[5]);
    z.extra_credit=stod(argv[6]);
    z.type_cost=stod(argv[7]);
    int n1=stoi(argv[8]),n2=stoi(argv[9]);
    bool check=stoi(argv[10])!=0;
    if(starts<1 || n1<1 || n2<1)throw runtime_error("bad search schedule");
    vector<Windows> window;
    for(int n=2;n<=5;n++)window.emplace_back(n,p.lines,p.ns,model.lp[n]);
    for(int r=0;r<starts;++r) {
        Random rng(seed+10007ULL*r);
        p.counts.fill(0.);
        for(int i=0;i<p.ns;i++){
            p.key[i]=rng.sample(model.prior,1.);
            p.counts[p.key[i]]+=p.freq[i];
        }
        double scale=double(p.n)/(p.ns*120.);
        int steps[]={52,48,36,28};
        double initial[]={72.,40.,24.,12.};
        for(int j=0;j<4;j++)p.stage(window[j],steps[j],initial[j]*scale,.8*scale,rng);
        z.load(p.key);
        z.print(r,"base");
        iota(z.order.begin(),z.order.end(),0);
        z.stage(n1,A+1,6.*scale,rng,check);
        z.print(r,"empty");
        z.stage(n2,int(z.values.size()),3.*scale,rng,check);
        z.print(r,"expanded");
    }
    return 0;
}
