// Exact membership of A X W Y Y X B with a letter-to-string key.
// A, W, B may be absent. Only equality is used, including inside X/W/Y.
#include <algorithm>
#include <array>
#include <cstring>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using namespace std;

namespace {
constexpr int CAP=3, NS=24, INF=100;
using Vec=array<int,NS>;
struct Key { Vec size{},pos{}; };
struct Shape { Vec size{}; int zero=0; };
struct Bucket {
    int x,y,w;
    vector<Shape> choices;
    Bucket(int a,int b,int c):x(a),y(b),w(c){}
};
struct Example { int p=0,x=0,y=0,w=0,z=0,begin=0,end=0; Key key; };
using Tally=array<array<long long,4>,3>;
struct Solver {
    string id,alpha;
    vector<int> x,y,w,prefix,suffix;
    int ni=0, ns=0, ymax=0;
    map<array<int,3>,vector<Shape>> index;
    vector<vector<Bucket>> local;
    Tally tally{};
    array<array<Example,4>,3> first{};
    bool detail=false,whole=false;
    const string* text=nullptr;
    int n=0,book=0,rev=0;
    vector<int> code(string s){
        if(s=="-")return {};
        vector<int> z;
        for(char a:s) {
            if(alpha.find(a)==string::npos)alpha.push_back(a);
            z.push_back(int(alpha.find(a)));
        }
        return z;
    }
    void build(int i,Shape& a) {
        if(a.zero>CAP)return;
        if(i<ni){
            for(int k=0;k<=CAP;k++){
                a.size[i]=k;
                a.zero+=!k;
                build(i+1,a);
                a.zero-=!k;
            }
            return;
        }
        auto width=[&](const vector<int>& v){
            int count=0;
            for(int j:v)count+=a.size[j];
            return count;
        };
        int u=width(x),v=width(y),r=width(w);
        if(!u&&!v&&!r)throw runtime_error("Empty core");
        index[{u,v,r}].push_back(a);
        ymax=max(ymax,v);
    }
    Solver(string label,string a,string b,string c,string d,string e,bool show):id(label),detail(show) {
        x=code(a); y=code(b); w=code(c); ni=int(alpha.size());
        prefix=code(d);suffix=code(e);ns=int(alpha.size());
        if(ns>NS||ni>10||!ni)throw runtime_error("Alphabet out of bounds");
        reverse(prefix.begin(),prefix.end());
        Shape t;t.size.fill(-1);
        build(0,t);
        local.resize(ymax+1);
        for(auto& [k,v]:index){
            auto& g=local[k[1]].emplace_back(k[0],k[1],k[2]);
            stable_sort(v.begin(),v.end(),[](auto& u,auto& h){return u.zero<h.zero;});
            g.choices=std::move(v);
        }
        index.clear();
    }
    inline bool same(int a,int b,int m) const {
        return !m||((*text)[a]==(*text)[b] && (m==1||memcmp(text->data()+a+1,text->data()+b+1,m-1)==0));
    }
    inline bool bind(const vector<int>& pattern,int start,Key& k)const{
        for(int s:pattern) {
            int m=k.size[s];
            if(k.pos[s]==-1) k.pos[s]=start;
            else if(!same(k.pos[s],start,m)) return false;
            start+=m;
        }
        return true;
    }
    // Extend the already instantiated core. Exhaust all free widths on the flanks.
    void extend(int i,int j,int a,int b,int zeros,Key& k,int& best,Example& win) const {
        if(zeros>=best || zeros>CAP)return;
        if(i==int(prefix.size())&&j==int(suffix.size())){
            win.key=k;win.begin=a;win.end=b;win.z=best=zeros;
            return;
        }
        bool left=(j==int(suffix.size()) ||
                  (i<int(prefix.size()) && (k.size[prefix[i]]>=0 || k.size[suffix[j]]<0)));
        int s=left?prefix[i]:suffix[j];
        int m=k.size[s];
        if(m>=0){
            int p=left?a-m:b;
            if(p<0 || p+m>n || !same(k.pos[s],p,m))return;
            extend(i+left,j+(!left),left?p:a,left?b:b+m,zeros,k,best,win);
        }else{
            for(int l:{1,2,3,0}){
                int p=left?a-l:b;
                if(p<0 || p+l>n || zeros+int(!l)>=best)continue;
                k.size[s]=l;k.pos[s]=p;
                extend(i+left,j+(!left),left?p:a,left?b:b+l,zeros+int(!l),k,best,win);
                k.size[s]=k.pos[s]=-1;
                if(best==zeros)return;
            }
        }
    }
    void record(int level,const Example& ex){
        int z=ex.z;
        if(!tally[level][z]++)first[level][z]=ex;
        if(detail || (whole&&level==2))line('E',level,1,ex);
    }
    void line(char what,int level,long long count,const Example& v)const{
        cout<<what<<' '<<book<<' '<<rev<<' '<<id<<' '<<level<<' '<<v.z<<' '<<count
            <<' '<<v.p<<' '<<v.x<<' '<<v.y<<' '<<v.w<<' '<<v.begin<<' '<<v.end<<' ';
        if(!level)cout<<'-';
        else for(int i=0;i<(level==1?ni:ns);i++){
            if(v.key.size[i]<0||v.key.pos[i]<0)throw runtime_error("incomplete witness");
            cout<<alpha[i]<<'='<<text->substr(v.key.pos[i],v.key.size[i])<<',';
        }
        cout<<'\n';
    }
    void attempt(int p,const Bucket& g) {
        int a=p-g.w-g.x, b=p+2*g.y+g.x;
        if(a<0||b>n||!same(a,p+2*g.y,g.x))return;
        Example hit;hit.p=p;hit.x=g.x;hit.y=g.y;hit.w=g.w;hit.begin=a;hit.end=b;
        hit.z=g.choices.front().zero;
        record(0,hit);
        int best=INF;
        bool matched=false;
        Example win=hit;
        for(const Shape& s:g.choices){
            if(s.zero>=best)break;
            Key k;
            k.size=s.size;k.pos.fill(-1);
            if(!bind(x,a,k)||!bind(y,p,k)||!bind(w,a+g.x,k))continue;
            if(!matched){hit.z=s.zero;hit.key=k;record(1,hit);matched=true;}
            extend(0,0,a,b,s.zero,k,best,win);
            if(best==s.zero)break;
        }
        if(best<INF)record(2,win);
    }
    void init(int i,int direction,const string& t){
        text=&t;book=i;rev=direction;n=int(t.size());tally={};
    }
    void finish(){
        for(int k=0;k<=2;k++)for(int z=0;z<=CAP;z++)
            if(tally[k][z])line('S',k,tally[k][z],first[k][z]);
    }
};
}
int main(int argc,char** argv)try{
    ios::sync_with_stdio(false);cin.tie(nullptr);
    bool detail=(argc>1&&string(argv[1])=="detail");
    int count;
    if(!(cin>>count)||count<=0)throw runtime_error("patterns missing");
    vector<Solver> all;all.reserve(count);
    int ymax=0;
    for(int i=0;i<count;i++){
        string name,a,b,c,d,e;
        if(!(cin>>name>>a>>b>>c>>d>>e))throw runtime_error("Bad pattern");
        auto& p=all.emplace_back(name,a,b,c,d,e,detail);
        p.whole=argc>1&&string(argv[1])=="whole";
        ymax=max(ymax,p.ymax);
    }
    vector<vector<pair<int,const vector<Bucket>*>>> by_y(ymax+1);
    for(int j=0;j<count;j++)for(int k=0;k<=all[j].ymax;k++)if(!all[j].local[k].empty())
        by_y[k].emplace_back(j,&all[j].local[k]);
    string t;int book=0;
    while(cin>>t){
        if(t.size()>=100000000)throw runtime_error("Book length");
        int n=int(t.size());
        for(int rev:{0,1}){
            if(rev)reverse(t.begin(),t.end());
            for(auto& m:all)m.init(book,rev,t);
            for(int v=0;v<=ymax;v++)if(!by_y[v].empty()){
                for(int p=0;p+2*v<=n;p++){
                    if(v && (t[p]!=t[p+v] || (v>1&&memcmp(t.data()+p+1,t.data()+p+v+1,v-1)!=0)))continue;
                    for(const auto& [i,groups]:by_y[v])for(const auto& g:*groups)all[i].attempt(p,g);
                }
            }
            for(auto& m:all)m.finish();
        }
        book++;
    }
    if(!book)throw runtime_error("Empty library");
    return 0;
}catch(const exception& e){
    cerr<<e.what()<<'\n';return 1;
}
