// Exhaustive equality checks (all offsets) and counts of top-k pair exceedances.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
using namespace std;

static void constraint(const string& text, int id, const vector<int>& symbols) {
    int n=int(text.size()), w=int(symbols.size());
    map<int,int> first;
    vector<pair<int,int>> tests;
    for (int j=0; j<w; ++j) {
        auto a=first.emplace(symbols[j],j);
        if (!a.second) tests.emplace_back(a.first->second,j);
    }
    int64_t hits=0;
    int at=-1;
    for (int i=0; i+w<=n; ++i) {
        bool ok=true;
        for (auto q:tests)
            if (text[i+q.first]!=text[i+q.second]) {ok=false;break;}
        if (ok) {if (!hits) at=i; ++hits;}
    }
    cout<<"E "<<id<<" "<<max(0,n-w+1)<<" "<<hits<<" "<<at<<"\n";
}
static void compare(const vector<int>& ids,int w,int p20,int p50) {
    int n=int(ids.size())+1;
    if (w<2 || w>n) return;
    int k[2]={20,50},ref[2]={p20,p50},cnt[2]={},high[2]={},at[2]={},ex[2]={};
    vector<int> above(w+1);
    array<int,484> hist{};
    for (int i=0;i<n-1;++i) {
        if (i>=w-1) {
            int level=hist[ids[i-w+1]]--;
            int rank=above[level]--;
            for(int t=0;t<2;++t) cnt[t]-=(rank<=k[t]);
        }
        int rank=++above[++hist[ids[i]]];
        for(int t=0;t<2;++t) {
            cnt[t]+=(rank<=k[t]);
            if(i<w-2)continue;
            if(cnt[t]>ref[t])++ex[t];
            if(cnt[t]>high[t]){high[t]=cnt[t];at[t]=i-w+2;}
        }
    }
    for(int t=0;t<2;++t)
        cout<<"W "<<w<<" "<<k[t]<<" "<<n-w+1<<" "<<ex[t]<<" "<<high[t]<<" "<<at[t]<<"\n";
}
int main(){
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string letters,text,line;
    if(!getline(cin,letters) || letters.size()!=22 || !getline(cin,text))return 1;
    vector<int> ids;
    for (int i=1;i<int(text.size());++i) {
        auto x=letters.find(text[i-1]),y=letters.find(text[i]);
        if (max(x,y)>=22)return 2;
        ids.push_back(int(x*22+y));
    }
    while(getline(cin,line)){
        istringstream s(line);
        char kind;
        int id,x,y;
        if(!(s>>kind>>id))return 3;
        if(kind=='W' && (s>>x>>y)){compare(ids,id,x,y);}
        else if(kind=='E'){
            vector<int> a;
            while(s>>x)a.push_back(x);
            if(a.empty())return 4;
            constraint(text,id,a);
        }else return 5;
    }
}
