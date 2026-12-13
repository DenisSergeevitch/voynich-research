#pragma once
#include "dictionary.hpp"
namespace local_cuts {
using namespace reading;
using Mask = __uint128_t;
const S anchor="qokCedy";
constexpr int split[]={3,4,5,6,1,2};
struct Check {
    S word;
    vector<pair<int,int>> units;
    Mask targets=0;
    bool fits(const Dictionary& d,const S& s,const int*pos,S& b)const{
        b.clear();
        for (auto [x,y]:units) b.append(s,pos[x],pos[y]-pos[x]);
        return d.found(b);
    }
    int make(const S& w){
        word=w;
        int last=-1;
        for(size_t x=0;x<w.size();){
            auto i=anchor.find(w[x]);
            if(i==S::npos)throw std::invalid_argument(w);
            size_t j=i+1;x++;
            while(x<w.size()&&j<7&&anchor[j]==w[x]){j++;x++;}
            units.emplace_back(int(i),int(j));
            for(int k=0;k<6;k++)if(split[k]==int(i)||split[k]==int(j))last=std::max(last,k);
        }
        return last+1;
    }
};
}
