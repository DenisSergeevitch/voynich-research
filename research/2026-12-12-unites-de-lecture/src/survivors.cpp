// Exhaustively score all streamed exact seven-unit tables. The first 28
// constraints are required for every column. Other rows are appended only
// to columns they belong to. No new cut or direction can be added here.
#include "dictionary.hpp"
#include <sstream>
#include <limits>
namespace {
using namespace reading;
constexpr int base=28;
using Conditions=vector<vector<int>>;
using Code3=std::array<Code,3>;
using Key=std::tuple<int,int,int,int,int,int>;
struct Shape {
    S alpha="qokCedy";
    vector<S> forms;
    vector<vector<int>> test;
    vector<S> names;
    Conditions scopes;
    int singleton=-1;
    explicit Shape(const char*path){
        std::ifstream in(path);
        int n=0,m=0;in>>n>>m;
        if(n<base||n>192||m<1||m>40)throw std::runtime_error("shape");
        for(int j=0;j<m;j++){
            S s;in>>s;names.push_back(s);scopes.emplace_back();
        }
        for(int i=0;i<n;i++){
            S w,flags;in>>w>>flags;
            if(int(flags.size())!=m||w.empty())throw std::runtime_error("bad test");
            forms.push_back(w);
            test.emplace_back();
            for(char c:w){
                auto j=alpha.find(c);
                if(j==S::npos)throw std::runtime_error("bad letter");
                test.back().push_back(int(j));
            }
            for(int j=0;j<m;j++){
                if(i<base){if(flags[j]!='1')throw std::runtime_error("must retain all 28");}
                else if(flags[j]=='1')scopes[j].push_back(i);
                else if(flags[j]!='0')throw std::runtime_error("invalid condition");
            }
        }
        if(!in||forms[0]!=alpha||!scopes[0].empty())throw std::runtime_error("order");
    }
};
struct Counts {
    Freq n=0;
    S sample;
    void add(const S&v){
        if(!n||sample>v)sample=v;
        n++;
    }
};
struct Review {
    Shape data;
    Lex words,attested;
    std::map<Key,Counts> hist;
    int dir;
    int mask;
    Val t;
    S example;
    std::ostream &details;
    std::ostream *witnesses=nullptr;
    // Assign a number to each output form, not the generating string.
    vector<S> spelling;
    std::unordered_map<S,int> id;
    vector<int> tags,valid,hit,observed;
    explicit Review(const char *f,std::ostream &raw):data(f),details(raw){
        const int n=int(data.test.size());
        spelling.resize(n);
        id.reserve(n*2);
        tags.resize(n);
        valid.resize(n);hit.resize(n);observed.resize(n);
    }
    void prepare(int r,const vector<S>&pool,const vector<S>&sources){
        dir=r;
        words.clear();attested.clear();
        words.reserve(pool.size()*2);
        attested.reserve(sources.size()*2);
        for(auto s:pool){
            if(r)std::reverse(s.begin(),s.end());
            words.insert(std::move(s));
        }
        for(auto s:sources){
            if(r)std::reverse(s.begin(),s.end());
            attested.insert(std::move(s));
        }
    }
    // Cache a lexical decision by form for this key.
    int compute(int i){
        if(valid[i])return hit[i];
        S &s=spelling[i];s.clear();
        for(int u:data.test[i])s+=t[u];
        auto z=id.emplace(s,i);
        int j=z.first->second;
        if(z.second){
            hit[i]=words.count(s);
            observed[i]=hit[i]&&attested.count(s);
        }else{
            hit[i]=hit[j];observed[i]=observed[j];
        }
        valid[i]=1;
        tags[i]=j;
        return hit[i];
    }
    void accept(int r,int mb,const S &v){
        if(r!=dir)throw std::runtime_error("wrong direction");
        example=v;
        std::istringstream parts(v);
        mask=0;
        for(int i=0;i<8;i++){
            S s;
            if(!std::getline(parts,s,'.')||s.empty())throw std::runtime_error("missing column");
            if(s=="-")s.clear();
            if(s.empty() && i<7)mask|=1<<i;
            t[i]=std::move(s);
        }
        if(mask!=mb||!t[7].empty())throw std::runtime_error("bad omission encoding");
        id.clear();
        std::fill(valid.begin(),valid.end(),0);
        int k=0,letters=0,nobs=0;
        unsigned used=0;
        for(int i=0;i<7;++i)for(char c:t[i]){
            if(c<'a'||c>'z')throw std::runtime_error("invalid spelling");
            used|=1u<<(c-'a');
        }
        letters=pop(used);
        Code3 initial{};
        for(int i=0;i<base;i++){
            if(!compute(i))throw std::runtime_error("broken prerequisite");
            if(tags[i]==i){k++;nobs+=observed[i];initial[0]|=Code(1)<<i;}
        }
        if(k>=17){
            details<<dir<<","<<mask<<","<<k<<","<<v<<",";
            for(int i=base;i<int(data.forms.size());i++)details<<compute(i);
            details<<"\n";
        }
        for(int index=0;index<int(data.scopes.size());index++){
            Code3 active=initial;
            bool ok=true;
            int unique=k;
            bool corpus=nobs==k;
            for(int i:data.scopes[index]){
                if(!compute(i)){ok=false;break;}
                const int j=tags[i],slot=j/64;
                const Code bit=Code(1)<<(j%64);
                if(!(active[slot]&bit)){
                    active[slot]|=bit;++unique;
                    corpus=corpus&&observed[i];
                }
            }
            if(ok){
                // Save counts at the exact mask level, including all null values.
                hist[{index,dir,mask,k,unique,letters*2+int(corpus)}].add(v);
                if(witnesses && data.names[index]=="sheet")
                    *witnesses<<dir<<","<<mask<<","<<v<<"\n";
            }
        }
    }
    void print(std::ostream &out)const{
        out<<"scope,reverse,mask,panel,distinct,letters,corpus,count,example\n";
        for(auto &[key,x]:hist){
            auto [index,r,m,k,n,tag]=key;
            out<<data.names[index]<<","<<r<<","<<m<<","<<k<<","<<n<<","<<tag/2<<","<<(tag%2)<<","<<x.n<<","<<x.sample<<"\n";
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=7&&argc!=8)throw std::runtime_error("survivors dict.txt corpus.txt scopes.txt tables.csv hist.csv high.csv [sheet.csv]");
    Dictionary pool(argv[1]);
    std::ifstream f(argv[2]),in(argv[4]);
    std::ofstream out(argv[5]),raw(argv[6]);
    vector<S> words;S s;
    while(f>>s)words.push_back(s);
    if(words.empty() || !f.eof())throw std::runtime_error("invalid corpus");
    raw<<"reverse,mask,panel,values,hits\n";
    Review u(argv[3],raw);
    std::ofstream wit;
    if(argc==8){
        wit.open(argv[7]);wit<<"reverse,mask,values\n";
        u.witnesses=&wit;
    }
    int rev=-1;
    if(!(in>>s)||s!="reverse,empty_bits,mask,values")throw std::runtime_error("invalid file");
    Freq total=0;
    while(in>>s){
        std::istringstream row(s);
        int d,b,z;char a,c,e;
        if(!(row>>d>>a>>b>>c>>z>>e>>s)||a!=','||c!=','||e!=','||z||
           d<rev||d<0||d>1)throw std::runtime_error("invalid input");
        if(rev!=d){rev=d;u.prepare(rev,pool.words,words);}
        u.accept(d,b,s);
        total++;
    }
    std::cout<<"Rechecked "<<total<<" tables."<<std::endl;
    u.print(out);
    return !in.eof()||!out||!raw||(argc==8&&!wit);
}
