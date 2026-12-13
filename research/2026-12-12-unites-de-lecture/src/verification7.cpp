// Independent coverage proof for qokchedy. Start with every split of every
// spelling and prune only when the miss budget has been exceeded and no
// requested subset can be satisfied. Every membership comparison is exact.
#include "dictionary.hpp"

namespace {
using namespace reading;
struct Phrase {
    S q,o,k,c,e,d,y,a,w,ok;
    Code code=0;
    S display()const{return id({q,o,k,c,e,d,y,"-"});}
};
struct Diversity {
    const vector<S> panel={"qokCedy","qokCdy","Cedy","Cdy","dy","qokedy","Cey",
        "qoky","qokey","Ceody","Ceky","okedy","oky","Cody","Cy","qokCey",
        "ykedy","okCey","okCedy","kCedy","okey","kedy","Ceo","dCedy",
        "kCdy","ody","okeody","qokCy"};
    map<pair<int,int>,Group> hist;
    void accept(const Dictionary &d,const Phrase &p){
        std::array<const S*,128> chars{};
        chars['q']=&p.q;chars['o']=&p.o;chars['k']=&p.k;chars['C']=&p.c;
        chars['e']=&p.e;chars['d']=&p.d;chars['y']=&p.y;
        set<S> words;
        set<char> letters;
        for(auto &c:panel[0]){
            for(auto v:*chars[int(c)])letters.insert(v);
        }
        for(const auto& g:panel){
            S s;
            for(auto u:g)s+=*chars[int(u)];
            if(!d.found(s))throw std::logic_error("invalid key");
            words.insert(s);
        }
        auto &cell=hist[{int(words.size()),int(letters.size())}];
        ++cell.count;
        if(cell.count==1)cell.example=p.display();
        else cell.example=std::min(cell.example,p.display());
    }
    bool impossible(int bits)const{
        S a=panel[0];
        for(const S&g:panel){
            bool all_zero=true;
            for(char c:g)if(!(bits&(1<<a.find(c))))all_zero=false;
            if(all_zero)return true;
        }
        return false;
    }
};
struct Recorder {
    const Dictionary &dict;
    int empty_bits;
    std::ostream *each=nullptr;
    Diversity *details=nullptr;
    map<Code,Group> cut;
    Freq count=0;
    // Compression is optional. The zero/literal controls and toy tests need
    // only the exact distance, so prune greater Hamming distances there.
    int bound=0;
    // A negative bound searches only the indicated subsets.
    void set(Phrase &p,int j,const S&s)const{
        if(!dict.found(s)) p.code|=Code(1)<<j;
    }
    void add(const Phrase &p){
        auto &g=cut[p.code];
        if(!g.count)g.example=p.display();
        ++g.count; ++count;
        if(details)details->accept(dict,p);
        if(each)*each<<dict.rev<<","<<empty_bits<<","<<p.code<<","<<p.display()<<"\n";
    }
    // Each split starts with qok | ch | e | dy.  Compute every known
    // obligation before a finer split. In verification mode retain only
    // the conflicts needed to try one or more selected subsets.
    vector<Code> todo;
    bool needed(Code code)const{
        if(pop(code)<=bound)return true;
        for(auto m:todo)if(!(code&m))return true;
        return false;
    }
    void run(){
        int v[7];for(int j=0;j<7;++j)v[j]=int(!(empty_bits&(1<<j)));
        const int Y=v[6], D=v[5], E=v[4], C=v[3], K=v[2], O=v[1], Q=v[0];
        const int W=D+Y,A=Q+O+K;
        for(auto &s:dict.lex){
            int n=int(s.size());
            if(n<A+C+E+W)continue;
            Phrase p;
            for(int a=A;a+C+E+W<=n&&(A||a==0);a++){
                p.a=s.substr(0,a);p.code=0;
                set(p,1,s.substr(a));
                if(!needed(p.code))continue;
                Code row=p.code;
                for(int b=a+C;b+E+W<=n&&(C||b==a);b++){
                    p.c=s.substr(a,b-a);p.code=row;
                    set(p,4,p.a+s.substr(b));
                    if(!needed(p.code))continue;
                    Code stem=p.code;
                    int final_start=W?b+E:n;
                    if(!W&&!E&&b!=n)continue;
                    for(int j=final_start;j+W<=n&&(E||j==b);j++){
                        p.e=s.substr(b,j-b);p.w=s.substr(j);p.code=stem;
                        set(p,0,s.substr(0,b)+p.w);
                        set(p,2,p.c+p.w);
                        set(p,3,p.w);
                        if(!needed(p.code))continue;
                        Code trunk=p.code;
                        for(int h=j+D;h+Y<=n&&(D||h==j);h++){
                            if(!Y&&h<n)continue;
                            p.d=s.substr(j,h-j);p.y=s.substr(h);p.code=trunk;
                            set(p,5,p.c+p.e+p.y);
                            set(p,6,p.a+p.y);
                            set(p,7,p.a+p.e+p.y);
                            set(p,13,p.c+p.y);
                            set(p,14,s.substr(0,j)+p.y);
                            set(p,22,p.d+p.c+p.e+p.w);
                            set(p,26,s.substr(0,b)+p.y);
                            if(!needed(p.code))continue;
                            Code tail=p.code;
                            for(int i=Q;i+O+K<=a&&(Q||i==Q);i++){
                                p.q=s.substr(0,i);p.ok=s.substr(i,a-i);p.code=tail;
                                set(p,10,p.ok+p.e+p.w);
                                set(p,11,p.ok+p.y);
                                set(p,16,p.ok+p.c+p.e+p.y);
                                set(p,17,s.substr(i));
                                set(p,19,p.ok+p.e+p.y);
                                if(!needed(p.code))continue;
                                Code mid=p.code;
                                for(int z=i+O;z+K<=a&&(O||z==i);z++){
                                    if(!K&&z<a)continue;
                                    p.o=s.substr(i,z-i);p.k=s.substr(z,a-z);
                                    p.code=mid;
                                    set(p,8,p.c+p.e+p.o+p.w);
                                    set(p,9,p.c+p.e+p.k+p.y);
                                    set(p,12,p.c+p.o+p.w);
                                    set(p,15,p.y+p.k+p.e+p.w);
                                    set(p,18,s.substr(z));
                                    set(p,20,p.k+p.e+p.w);
                                    set(p,21,p.c+p.e+p.o);
                                    set(p,23,p.k+p.c+p.w);
                                    set(p,24,p.o+p.w);
                                    set(p,25,p.ok+p.e+p.o+p.w);
                                    if(needed(p.code))add(p);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=6 && argc!=7)throw std::runtime_error("verification7 lexicon.txt cutoff zero subsets.txt result.csv [individuals.csv]");
    Dictionary dict(argv[1]);
    std::ofstream out(argv[5]);
    vector<Code> todo;std::ifstream in(argv[4]);Code m;
    while(in>>m)todo.push_back(m);
    if(!in.eof())throw std::runtime_error("invalid input");
    int z=std::stoi(argv[3]),cut=std::stoi(argv[2]);
    if(z < -5 || (z>6&&z<128) || z>255)throw std::runtime_error("unrecognized null specification");
    bool all_masks=z<=-3 || z>=128;
    bool rates=z==-4;
    // -5 streams every exact table, skipping masks that force empty groups.
    if((rates||z==-5)&&(cut!=0 || argc!=7 || !todo.empty()))throw std::runtime_error("only exact keys for diversity");
    std::ofstream all;
    if(argc==7){
        all.open(argv[6]);
        all<<(rates?"reverse,empty_bits,distinct,letters,n,example\n":"reverse,empty_bits,mask,values\n");
    }
    out<<"reverse,"<<(all_masks?"empty_bits":"null")<<",mask,n,example\n";
    for(int r=0;r<=1;r++){
        dict.orient(r);
        int start=z>=128?z-128:(z<=-2?0:z);
        int stop=z>=128?z-128:(all_masks?127:(z==-2?6:z));
        for(int i=start;i<=stop;i++){
            int empty_bits=all_masks?i:(i==-1?0:(1<<i));
            Diversity div;
            Recorder q{dict,empty_bits,(argc==7&&!rates)?&all:nullptr,rates?&div:nullptr,{},0,cut,todo};
            if((!rates && z!=-5) || !div.impossible(empty_bits))q.run();
            for(auto &[pair,item]:div.hist){
                all<<r<<","<<i<<","<<pair.first<<","<<pair.second<<","<<item.count<<","<<item.example<<"\n";
            }
            for(auto &[code,item]:q.cut)
                out<<r<<","<<i<<","<<code<<","<<item.count<<","<<item.example<<"\n";
            out.flush();
            std::cout<<r<<" null "<<i<<" retained "<<q.count<<" signatures "<<q.cut.size()<<std::endl;
        }
    }
    return !out || (argc==7&&!all);
}
