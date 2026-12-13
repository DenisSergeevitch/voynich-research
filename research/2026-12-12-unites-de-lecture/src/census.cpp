// Filter the complete 28-type enumeration by additional sets of constraints.
// The order of retained tables is normalized later in Python.
#include "dictionary.hpp"
#include <sstream>
using namespace reading;
int main(int argc,char**argv){
    if(argc!=6)return 2;
    Dictionary d(argv[1]);std::ifstream form(argv[2]),in(argv[3]);
    std::ofstream out(argv[4]),hist(argv[5]);
    vector<vector<int>> extra;
    S w,letters="qokCedy";int n,m;
    form>>n>>m;
    for(int i=0;i<n;i++){
        if(!(form>>w))return 3;
        vector<int> ids;
        for(char c:w){
            auto pos=letters.find(c);
            if(pos==S::npos)throw std::invalid_argument("sign");
            ids.push_back(int(pos));
        }
        extra.push_back(std::move(ids));
    }
    if(!(in>>w)||w!="reverse,empty_bits,mask,values")throw std::logic_error("heading");
    map<tuple<int,int,int>,Freq> counts;
    int prev=-1;
    out<<"reverse,mask,values,passes_all\n";
    while(in>>w){
        std::istringstream row(w);
        int direction,mask,code;char a,b,c;S values;
        if(!(row>>direction>>a>>mask>>b>>code>>c>>values)||a!=','||b!=','||c!=','||
           direction<prev||direction<0||direction>1||code)throw std::logic_error("table");
        if(direction!=prev){d.orient(direction);prev=direction;}
        ++counts[{direction,mask,28}];
        Val t;size_t x=0;int test=0;
        for(int i=0;i<8;i++){
            auto y=values.find('.',x);
            if((i==7)!=(y==S::npos))throw std::logic_error("count");
            t[i]=values.substr(x,y-x);x=y+1;
            if(t[i]=="-"){t[i].clear();test|=1<<i;}
        }
        if(test!=mask+128)throw std::logic_error("null mask");
        int pos=0;
        for(;pos<n;pos++){
            S s;
            for(int sign:extra[pos])s+=t[sign];
            if(!d.found(s))break;
        }
        if(pos>=m){
            ++counts[{direction,mask,85}];
            if(pos==n)++counts[{direction,mask,170}];
            out<<direction<<","<<mask<<","<<values<<","<<(pos==n)<<"\n";
        }
    }
    hist<<"reverse,mask,scope,n\n";
    for(auto &[k,v]:counts){
        auto [r,i,j]=k;hist<<r<<","<<i<<","<<j<<","<<v<<"\n";
    }
    return !in.eof()||!hist||!out;
}
