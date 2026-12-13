// Second implementation of the extension count. It consumes only the surviving
// seven-sign tables, real group strings, and the finite spelling inventory.
#include "dictionary.hpp"
#include <functional>
#include <limits>
#include <numeric>
namespace {
using namespace reading;
using Big=__uint128_t;
using Table=std::array<S,128>;
using Many=vector<S>;
using Outputs=set<S>;
const S seven="qokCedy",twelve="qokCedyERltS",core=twelve+"arsp",free_signs="mTfPF";
S decimal(Big x) {
    S t;
    do {t=char('0'+int(x%10))+t;x/=10;}while(x);
    return t;
}
void accumulate_checked(Big &a,Big b){
    if(a+b<a)throw std::overflow_error("counter");
    a+=b;
}
Big times(Big a,Big b){
    if(a&&std::numeric_limits<Big>::max()/a<b)throw std::overflow_error("product");
    return a*b;
}
S join(const S&s,const Table&t,char hole=0){
    S w;
    for(auto a:s){
        if(a==hole)w+="*";
        else w+=t[int(a)];
    }
    return w;
}
S piece(const S&s,const S&v) {
    S r;
    for(auto k:s)if(k=='*')r+=v;else r+=k;
    return r;
}
Many patterns(const Many&w,const Table&t,char hole) {
    Outputs out;
    for(auto &x:w)out.insert(join(x,t,hole));
    return Many(out.begin(),out.end());
}
using Sequence=vector<unsigned int>;
struct Pool {
    vector<S> words;
    const Dictionary& lex;
    std::unordered_map<S,Sequence> index;
    map<Many,Many> answers;
    explicit Pool(const Dictionary&d):lex(d) {
        for(auto &original:d.words){
            S w=original;
            if(d.rev)std::reverse(w.begin(),w.end());
            auto pos=unsigned(words.size());
            words.push_back(w);
            for(int i=1;i<=3&&unsigned(i)<=w.size();++i){
                index["^"+w.substr(0,i)].push_back(pos);
                index["$"+w.substr(w.size()-i)].push_back(pos);
            }
        }
    }
    bool legal(const Many&qs,const S&v)const{
        for(auto &q:qs)if(!lex.found(piece(q,v)))return false;
        return true;
    }
    const Many& get(const Many&qs){
        auto r=answers.try_emplace(qs);
        auto &answer=r.first->second;
        if(!r.second)return answer;
        if(qs.empty())throw std::logic_error("no anchor");
        const Sequence*sel=nullptr;
        auto anchor=qs[0];
        for(auto &q:qs){
            if(q.find('*')==S::npos)throw std::logic_error("missing variable");
            int n=int(std::min(size_t(3),q.find('*')));
            int v=int(std::min(size_t(3),q.size()-1-q.rfind('*')));
            for(auto &key:Many{"^"+q.substr(0,n),"$"+q.substr(q.size()-v)}){
                if(key.size()==1)continue;
                const auto &s=index[key];
                if(!sel||s.size()<sel->size()){sel=&s;anchor=q;}
            }
        }
        auto need=std::count(anchor.begin(),anchor.end(),'*');
        size_t at=anchor.find('*');
        auto consider=[&](const S&w){
            int width=int(w.size())-int(anchor.size())+int(need);
            if(width<0||width%need)return;
            auto x=w.substr(at,width/need);
            if(piece(anchor,x)==w&&legal(qs,x))answer.push_back(x);
        };
        if(sel){for(auto i:*sel)consider(words[i]);}
        else{for(auto&w:words)consider(w);}
        return answer;
    }
};
bool begins(const S&w,const S&q){return q.size()<=w.size()&&w.compare(0,q.size(),q)==0;}
bool ends(const S&w,const S&q){return q.size()<=w.size()&&w.compare(w.size()-q.size(),q.size(),q)==0;}

struct Stage {
    Many base,cross,entire;
    map<char,Many> solo;
    void add(const S&w,const S&b){
        set<char> unseen;
        for(auto u:w)if(b.find(u)==S::npos)unseen.insert(u);
        if(unseen.empty())base.push_back(w);
        else if(unseen.size()==1)solo[*unseen.begin()].push_back(w);
        else cross.push_back(w);
        entire.push_back(w);
    }
};
struct Window {
    Stage s12,s16,last;
    Many in,IN,JN,simple;
    explicit Window(const Many&ws){
        for(auto &w:ws){
            if(w.find_first_not_of(twelve)==S::npos)s12.add(w,seven);
            if(w.find_first_not_of(core)==S::npos)s16.add(w,twelve);
            last.add(w,core);
        }
        for(auto &w:last.cross){
            auto v=w.substr(0,w.size()-1);
            if(!ends(w,"n"))throw std::logic_error("Unexpected compound");
            if(w=="CKaIn")continue;
            if(ends(v,"i")){v.back()='X';in.push_back(v);}
            else if(ends(v,"I")){v.back()='X';IN.push_back(v);}
            else if(ends(v,"J")){v.back()='X';JN.push_back(v);}
            else throw std::logic_error(w);
            if(v.substr(0,v.size()-1).find_first_not_of(core)!=S::npos)throw std::logic_error(v);
        }
        assert(std::count(last.cross.begin(),last.cross.end(),"CKaIn")==1);
        for(auto&w:ws)if(w.find_first_of(free_signs)==S::npos&&w.find_first_of("JK")==S::npos)simple.push_back(w);
        for(auto &[u,seq]:last.solo)if((free_signs+"iInK").find(u)==S::npos)throw std::logic_error(seq[0]);
    }
};

using Choice=vector<Many>;
struct Option {
    Many equations;
    const Many* vals=nullptr;
    size_t maximum=0;
};
// Search only for a violation of the claimed bound. Try the sparsest domains
// first. Limit large domains only by skipping a whole subtree if the sum of
// per-component maxima cannot reach the requested number of distinct outputs.
bool exceeds(Outputs&seen,vector<Option>&opts,size_t i,size_t target){
    if(seen.size()>target)return true;
    if(i==opts.size())return false;
    size_t n=seen.size();
    for(size_t j=i;j<opts.size();++j)n+=opts[j].maximum;
    if(n<=target)return false;
    size_t must=n-target;
    auto &opt=opts[i];
    set<Many>done;
    for(auto &x:*opt.vals){
        Many dif;
        for(auto &q:opt.equations){
            auto s=piece(q,x);
            if(seen.insert(s).second)dif.push_back(s);
        }
        std::sort(dif.begin(),dif.end());
        if(dif.size()+must>opt.maximum && done.insert(dif).second){
            if(exceeds(seen,opts,i+1,target))return true;
        }
        for(auto &s:dif)seen.erase(s);
    }
    return false;
}

struct Summary {
    size_t parents=0,t12=0,t16=0,working=0,working12=0,simple_max=0,verified=0;
    Big total=0,literal_i=0,literal_e=0,literal_both=0;
};
struct Check {
    Pool&p;
    Window win;
    Summary s;
    size_t claimed;
    map<pair<Many,S>,Many> jends;
    Check(Pool&d,const Many&words,size_t value):p(d),win(words),claimed(value){}
    template<class Func>void extend(Table&t,const S&alpha,Stage&w,Func f){
        vector<const Many*> opts;
        for(auto u:alpha){
            const auto &arr=p.get(patterns(w.solo.at(u),t,u));
            if(arr.empty())return;
            opts.push_back(&arr);
        }
        std::function<void(size_t)> rec=[&](size_t j){
            if(j<opts.size()){
                for(auto &a:*opts[j]){t[int(alpha[j])]=a;rec(j+1);}
                return;
            }
            for(auto &g:w.cross)if(!p.lex.found(join(g,t)))return;
            f();
        };
        rec(0);
    }
    void last(Table&t){
        auto &st=win.last;
        map<char,Many> qs;
        for(auto &[c,groups]:st.solo)qs[c]=patterns(groups,t,c);
        map<char,const Many*> values;
        Big free_count=1;
        for(auto u:free_signs){
            values[u]=&p.get(qs[u]);
            free_count=times(free_count,values[u]->size());
        }
        if(!free_count)return;
        auto ia=patterns(win.in,t,'X'),ib=patterns(win.IN,t,'X'),ic=patterns(win.JN,t,'X');
        auto &within=p.get(ia);
        Big all=0,lit=0;
        // Start at an isolated i. Only suffixes produced by stripping that i
        // from a legal "in" can satisfy qokan. Test II+n directly on all words.
        for(auto &i:p.get(qs['i']))for(auto &y:within){
            if(!begins(y,i))continue;
            t['i']=i;
            t['n']=y.substr(i.size());
            if(!p.legal(qs['n'],t['n']))continue;
            for(auto &ii:p.get(qs['I'])){
                t['I']=ii;
                S pair=ii+t['n'];
                if(!p.legal(ib,pair))continue;
                auto kt=qs['K'];
                kt.push_back(join("CKaIn",t,'K'));
                std::sort(kt.begin(),kt.end());
                kt.erase(std::unique(kt.begin(),kt.end()),kt.end());
                auto &kk=p.get(kt);
                if(kk.empty())continue;
                auto r=jends.try_emplace({ic,t['n']});
                auto &jj=r.first->second;
                if(r.second)for(auto &z:p.get(ic))if(ends(z,t['n']))jj.push_back(z.substr(0,z.size()-t['n'].size()));
                if(jj.empty())continue;
                accumulate_checked(all,times(kk.size(),jj.size()));
                if(i+i==ii&&p.legal(ic,ii+i+t['n']))accumulate_checked(lit,kk.size());
                Outputs base;
                for(auto &w:win.simple){
                    auto word=join(w,t);
                    assert(p.lex.found(word));
                    base.insert(word);
                }
                s.simple_max=std::max(s.simple_max,base.size());
                vector<Option> parts;
                for(char u:free_signs)parts.push_back({qs[u],values[u],qs[u].size()});
                Many jt;
                for(auto &expr:ic)jt.push_back(piece(expr,"*"+t['n']));
                parts.push_back({jt,&jj,jt.size()});
                parts.push_back({kt,&kk,kt.size()});
                size_t upper=base.size();
                for(auto &elem:parts)upper+=elem.maximum;
                if(upper<=claimed)continue;
                // Bound distinct gains against the fixed words separately.
                std::stable_sort(parts.begin(),parts.end(),[](auto&a,auto&b){return a.vals->size()<b.vals->size();});
                for(auto &elem:parts){
                    size_t m=0;
                    for(auto &x:*elem.vals){
                        Outputs delta;
                        for(auto &e:elem.equations){
                            auto z=piece(e,x);
                            if(base.find(z)==base.end())delta.insert(z);
                        }
                        m=std::max(m,delta.size());
                        if(m==elem.maximum)break;
                    }
                    upper-=elem.maximum-m;elem.maximum=m;
                    if(upper<=claimed)break;
                }
                if(upper<=claimed)continue;
                ++s.verified;
                if(exceeds(base,parts,0,claimed))throw std::runtime_error("Diversity bound violated");
            }
        }
        if(!all)return;
        ++s.working;
        accumulate_checked(s.total,times(free_count,all));
        accumulate_checked(s.literal_i,times(free_count,lit));
        if(t['E']==t['e']+t['e']&&t['R']==t['E']+t['e']){
            accumulate_checked(s.literal_e,times(free_count,all));
            accumulate_checked(s.literal_both,times(free_count,lit));
        }
    }
    void first(Table&t){
        ++s.parents;
        for(auto &g:win.s12.base)assert(p.lex.found(join(g,t)));
        extend(t,"StlER",win.s12,[&](){
            ++s.t12;
            auto n0=s.working;
            extend(t,"psra",win.s16,[&](){++s.t16;last(t);});
            if(s.working>n0)++s.working12;
        });
    }
};
}
int main(int argc,char**argv){
    if(argc!=4&&argc!=5)throw std::runtime_error("cross26 lex tests out [cases]");
    const int cases=argc==5?std::stoi(argv[4]):3;
    if(cases!=1&&cases!=3)throw std::runtime_error("cases must be 1 or 3");
    Dictionary dictionary(argv[1]);
    std::ifstream in(argv[2]);std::ofstream out(argv[3]);
    out<<"scope,reverse,seven,twelve,sixteen,bases,extended,total,literal_i,literal_e,both,frontier,search,maximum\n";
    for(int rev:{0,1}){
        dictionary.orient(rev);Pool p(dictionary);
        for(int z=0;z<cases;z++){
            int direction;S scope;
            size_t n_words,n_keys,bound;
            if(!(in>>direction>>scope>>n_words>>n_keys>>bound)||direction!=rev)throw std::runtime_error("Wrong header");
            Many words(n_words);
            for(auto &v:words)in>>v;
            Check result(p,words,bound);
            for(size_t j=0;j<n_keys;j++){
                Table key{};
                for(auto c:seven){S v;in>>v;key[int(c)]=v=="-"?"":v;}
                result.first(key);
            }
            Table witness{};
            for(auto c:core+free_signs+"iIJnK"){S v;in>>v;witness[int(c)]=v=="-"?"":v;}
            Outputs hit;
            for(auto &w:words){
                auto v=join(w,witness);
                if(!dictionary.found(v))throw std::runtime_error("Invalid witness");
                hit.insert(v);
            }
            if(hit.size()!=bound)throw std::runtime_error("Witness does not attain bound");
            const auto &s=result.s;
            out<<scope<<","<<rev<<","<<s.parents<<","<<s.t12<<","<<s.t16<<","<<s.working12<<","<<s.working<<","
               <<decimal(s.total)<<","<<decimal(s.literal_i)<<","<<decimal(s.literal_e)<<","<<decimal(s.literal_both)
               <<","<<s.simple_max<<","<<s.verified<<","<<bound<<"\n";
            out.flush();std::cerr<<"Verified "<<scope<<" "<<rev<<" <= "<<bound<<"\n";
        }
    }
    if(!in||!out)throw std::runtime_error("Input or output failure");
}
