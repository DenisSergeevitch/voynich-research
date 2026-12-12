// Independent top-50 check. Sorted list of all 484 counts, no frequency thresholds.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>
using namespace std;
struct Rank {
    static const int size=484;
    array<int,size> counts={},rank{},token{};
    int sum=0;
    Rank(){
        for(int i=0;i<size;++i)rank[i]=token[i]=i;
    }
    void change(int id,int inc){
        int pos=rank[id],i=pos,v=counts[id];
        if(inc==1){
            while(i>0 && counts[token[i-1]]==v) --i;
        }else{
            while(i+1<size && counts[token[i+1]]==v) ++i;
        }
        rank[token[i]]=pos;
        rank[id]=i;
        swap(token[i],token[pos]);
        counts[id]+=inc;
        if(i<50)sum+=inc;
    }
};
int main(){
    ios::sync_with_stdio(false);
    string letters,text;
    cin>>letters>>text;
    if(letters.size()!=22 || text.size()<2)return 1;
    int n=int(text.size());
    vector<int> ids;
    for(int i=1;i<n;++i){
        auto a=letters.find(text[i-1]),b=letters.find(text[i]);
        if(a==string::npos || b==string::npos)return 2;
        ids.push_back(int(a*22+b));
    }
    int width;
    while(cin>>width){
        if(width<2 || width>n)return 3;
        Rank u;
        int best=0,at=0;
        for(int j=0;j<n-1;++j){
            if(j>=width-1)u.change(ids[j-width+1],-1);
            u.change(ids[j],1);
            if(j>=width-2 && u.sum>best){best=u.sum;at=j-width+2;}
        }
        cout<<width<<" "<<best<<" "<<at<<"\n";
    }
}
