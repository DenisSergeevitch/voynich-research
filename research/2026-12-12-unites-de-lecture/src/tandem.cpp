// Exhaustive unbounded word equation for f108r.7 slots 2 through 5.
// q=A, ok=B, edy=C, ch=D.  X=BC, L=AB, Z=DC.
// The required continuous text is X L Z Z L C, with X,Z nonempty.
// Substrings of equal length 2^j have the same class iff exactly equal.
// No fingerprints, length caps or probabilistic equality tests.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
namespace {
using S=std::string;
using VI=std::vector<int>;
using Count=std::uint64_t;
struct Level {
    VI eq,prev;
    int classes=0;
    void links(){
        prev.resize(eq.size());
        VI tail(classes+1,-1);
        for(int i=0;i<int(eq.size());i++){
            prev[i]=tail[eq[i]];
            tail[eq[i]]=i;
        }
    }
};
struct Text {
    S s;
    int n;
    std::vector<Level> levels;
    VI lg;
    explicit Text(S seq):s(std::move(seq)),n(int(s.size())),lg(n+1,0){
        if(n<2)return;
        for(int i=2;i<=n;i++)lg[i]=1+lg[i/2];
        Level a;
        for(char c:s){
            if(c<'a'||c>'z')throw std::invalid_argument("unexpected symbol");
            a.eq.push_back(int(c-'a'));a.classes=26;
        }
        a.links();levels.push_back(std::move(a));
        for(int k=1;2*k<=n;k*=2){
            const auto&r=levels.back();
            int m=n-2*k+1;
            VI arr(m),buf(m);std::iota(arr.begin(),arr.end(),0);
            // Two stable counting passes sort pairs of k-blocks.
            for(int j:{k,0}){
                VI counts(r.classes+1,0);
                for(int p:arr)counts[r.eq[p+j]+1]++;
                std::partial_sum(counts.begin(),counts.end(),counts.begin());
                for(int p:arr)buf[counts[r.eq[p+j]]++]=p;
                arr.swap(buf);
            }
            Level l;l.eq.resize(m);
            int last=-1;
            for(int p:arr){
                if(last<0||r.eq[p]!=r.eq[last]||r.eq[p+k]!=r.eq[last+k])++l.classes;
                l.eq[p]=l.classes-1;last=p;
            }
            if(l.classes==m)break; // no two positions share a prefix this long
            l.links();levels.push_back(std::move(l));
        }
    }
    bool same(int i,int j,int len)const{
        if(!len||i==j)return true;
        int h=lg[len];
        if(h>=int(levels.size()))return false;
        const auto& e=levels[h].eq;int d=len-(1<<h);
        return e[i]==e[j]&&e[i+d]==e[j+d];
    }
};
struct Run {
    const Text&t;
    std::ostream&f;
    int book,rev;
    Count squares=0,mirrors=0,hits=0;
    void candidate(int s,int z,int l){
        // s points to the first Z. L lies before s and again after ZZ.
        ++mirrors;
        int end=s+2*z+l;
        // C is a suffix of Z, and follows the second L.
        for(int c=0;c<=std::min({z,s-l,t.n-end});c++){
            if(!t.same(s+z-c,end,c)||!t.same(s-l-c,end,c))continue;
            int upper=std::min(l,s-l-c);
            // X can be C alone, subject to the nonempty-group rule.
            for(int b=0;b<=upper;b++){
                if(b&&!t.same(s-l-c-b,s-b,b))break;
                if(!b&&!c)continue;
                ++hits;
                f<<book<<' '<<rev<<' '<<s-l-c-b<<' '<<l-b<<' '<<b<<' '<<c<<' '<<z-c<<'\n';
            }
        }
    }
    void middle(int s,int z){
        ++squares;
        int j=s+2*z;
        int bound=std::min(s,t.n-j);
        if(!s||j==t.n)return;
        // A zero L is allowed, but then X=C must be positive.
        candidate(s,z,0);
        for(int h=0;h<int(t.levels.size())&&(1<<h)<=bound;h++){
            const auto&lev=t.levels[h];
            int k=1<<h;
            for(int i=lev.prev[j];i>=std::max(0,s-2*k+1);i=lev.prev[i]){
                int l=s-i;
                if(l<k||l>bound)continue;
                if(lev.eq[s-k]==lev.eq[j+l-k])candidate(s,z,l);
            }
        }
    }
    void run(){
        // Every square has a unique power k such that k<=z<2k.
        // Its second copy begins at j, from which prev finds its first copy.
        for(int h=0;h<int(t.levels.size());h++){
            int k=1<<h;const auto&lev=t.levels[h];
            for(int j=k;j+k<=t.n;j++){
                for(int i=lev.prev[j];i>=std::max(0,j-2*k+1);i=lev.prev[i]){
                    int z=j-i;
                    if(z<k||j+z>t.n)continue;
                    if(lev.eq[j-k]==lev.eq[j+z-k])middle(i,z);
                }
            }
        }
    }
};
}
int main(int argc,char**argv){
    if(argc!=4)return 2;
    std::ifstream in(argv[1]);std::ofstream f(argv[2]),log(argv[3]);
    if(!in||!f||!log)throw std::runtime_error("missing input or output");
    int i;S s;
    log<<"book,reverse,n,levels,squares,mirrors,hits\n";
    while(in>>i>>s){
        for(int rev:{0,1}){
            if(rev)std::reverse(s.begin(),s.end());
            Text t(s);Run r{t,f,i,rev};
            r.run();
            log<<i<<","<<rev<<","<<s.size()<<","<<t.levels.size()<<","<<r.squares<<","<<r.mirrors<<","<<r.hits<<"\n";
        }
    }
    return !in.eof()||!log||!f;
}
