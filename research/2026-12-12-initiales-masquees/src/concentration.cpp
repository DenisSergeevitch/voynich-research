// Exhaustive concentration maxima and minimum disagreement with a deterministic map.
// All offsets are zero-based in the supplied normalized letter stream.
#include <algorithm>
#include <array>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
static constexpr int A=22;
struct Threshold {
    int k,current=0,best=0,offset=0;
};
static void peak(const vector<int>& s,int width,int m,const vector<int>& ks){
    if(int(s.size())<width || width<m) return;
    int alph=1;
    for(int i=0;i<m;++i)alph*=A;
    vector<int> hist(alph,0),ge(width+1,0);
    vector<Threshold> ts;
    for(int k:ks)ts.push_back({k,0,0,0});
    int w=width-m+1;
    vector<int> queue(w);
    int head=0;
    int value=0;
    for(int j=0;j<int(s.size());++j){
        value=(value*A+s[j])%alph;
        if(j<m-1)continue;
        int outgoing=queue[head];
        queue[head]=value;
        if(++head==w)head=0;
        bool full=(j>=width);
        if(full && outgoing==value) continue;
        // Removing one x changes top-k by -1 exactly when the old count level
        // contains at most k types at or above it. Reverse for the new x.
        int lose=full?ge[hist[outgoing]--]--:alph+1;
        int take=++ge[++hist[value]];
        if(lose==take)continue;
        for(auto& t:ts){
            t.current+=(t.k>=take)-(t.k>=lose);
            if(t.current>t.best){
                t.best=t.current;
                t.offset=max(0,j+1-width);
            }
        }
    }
    for(auto t:ts)cout<<"M "<<width<<" "<<m<<" "<<t.k<<" "<<t.best<<" "<<t.offset<<"\n";
}
static void nearest(const vector<int>& s,int label,const vector<int>& key){
    int n=int(s.size()),w=int(key.size());
    if(w<1 || w>255 || w>n)throw runtime_error("requires 1..255 units and long text");
    vector<vector<int>> pos(*max_element(key.begin(),key.end())+1);
    for(int i=0;i<w;++i)pos[key[i]].push_back(i);
    stable_sort(pos.begin(),pos.end(),[](const auto& a,const auto& b){return a.size()>b.size();});
    int best=w+1,offset=-1;
    long count=0;
    vector<int> freq(A,0);
    for(int i=0;i<=n-w;++i){
        int loss=0;
        for(const auto& ids:pos){
            int len=int(ids.size());
            if(len<2 || loss>best)break;
            if(len==2){
                loss+=int(s[i+ids[0]]!=s[i+ids[1]]);
                continue;
            }
            fill(freq.begin(),freq.end(),0);
            int modal=0;
            for(int j:ids)modal=max(modal,++freq[s[i+j]]);
            loss+=len-modal;
        }
        if(loss<best){best=loss;offset=i;count=1;}
        else if(loss==best)++count;
    }
    cout<<"D "<<label<<" "<<w<<" "<<best<<" "<<offset<<" "<<count<<"\n";
}
int main(){
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string raw,line;
    if(!getline(cin,raw))return 2;
    vector<int> s;
    for(char x:raw){
        if(x<'a' || x>='a'+A)return 2;
        s.push_back(x-'a');
    }
    while(getline(cin,line)){
        istringstream input(line);
        char op;
        int id,x,m=0;
        if(!(input>>op>>id))return 2;
        if(op=='M' && !(input>>m))return 2;
        vector<int> v;
        while(input>>x)v.push_back(x);
        if(v.empty())return 2;
        if(op=='M')peak(s,id,m,v);
        else if(op=='D')nearest(s,id,v);
        else return 2;
    }
}
