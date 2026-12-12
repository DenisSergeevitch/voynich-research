// Exhaustive equality constraints, ASCII input. Word boundaries are a separate flag.
#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
struct Cell { long count=0; int first=-1; };
using Key=array<int,5>; // shape, X, Y, equal, all word boundaries
static void note(map<Key,Cell>& cells,const Key& k,int pos){
    auto &v=cells[k];
    if (!v.count++) v.first=pos;
}
static void motifs(const string& s,const vector<bool>& b,int cap){
    int n=int(s.size());
    map<Key,Cell> cells;
    for(int y=1;y<=cap;++y){
        for (int j=1;j+2*y<n;++j){
            if(s[j]!=s[j+y] || (y>1 && s.compare(j+1,y-1,s,j+y+1,y-1))) continue;
            int r=j+2*y;
            bool inner=b[j] && b[j+y] && b[r];
            for(int x=1;x<=min({cap,j,n-r});++x){
                int i=j-x;
                if(s[i]!=s[r] || (x>1 && s.compare(i+1,x-1,s,r+1,x-1))) continue;
                int equal=(x==y && s.compare(i,x,s,j,y)==0);
                bool closed=inner && b[i] && b[r+x];
                note(cells,{0,x,y,equal,int(closed)},i);
                if (i>=x && !s.compare(i-x,x,s,i,x))
                    note(cells,{1,x,y,equal,int(closed && b[i-x])},i-x);
                if (r+2*x<=n && !s.compare(r,x,s,r+x,x))
                    note(cells,{2,x,y,equal,int(closed && b[r+2*x])},i);
            }
        }
    }
    for (const auto& p:cells){
        cout<<"M ";
        for(int x:p.first) cout<<x<<" ";
        cout<<p.second.count<<" "<<p.second.first<<"\n";
    }
}
static void pattern(const string& s,int label,const vector<int>& v){
    vector<pair<int,int>> checks;
    map<int,int> first;
    for(int i=0;i<int(v.size());++i){
        auto r=first.emplace(v[i],i);
        if(!r.second) checks.emplace_back(i,r.first->second);
    }
    int n=int(s.size()),w=int(v.size());
    int best=-1,pos=-1;
    long count=0;
    for(int i=0;i<n;++i){
        int matched=min(w,n-i);
        for(auto q:checks){
            if(q.first>=matched) break;
            if(s[i+q.first]!=s[i+q.second]){matched=q.first;break;}
        }
        if(matched==w) ++count;
        if(matched>best){best=matched;pos=i;}
    }
    cout<<"P "<<label<<" "<<checks.size()<<" "<<count<<" "<<best<<" "<<pos<<"\n";
}
int main(int argc,char **argv){
    if(argc!=2) return 2;
    int cap=stoi(argv[1]);
    if(cap<1 || cap>1024) return 2;
    string s,line,w;
    vector<bool> b(1,true);
    if(!getline(cin,line)) return 2;
    istringstream words(line);
    while(words>>w){s+=w;b.resize(s.size()+1,false);b.back()=true;}
    if(s.empty()) return 2;
    motifs(s,b,cap);
    while(getline(cin,line)){
        istringstream patternrow(line);
        int label,u;
        if(!(patternrow>>label)) return 2;
        vector<int> v;
        while(patternrow>>u)v.push_back(u);
        if(v.empty())return 2;
        pattern(s,label,v);
    }
}
