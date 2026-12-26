// bake <avatar.fbx> <walk.fbx> <out_dir> <prefix> <nframes>: skin the avatar at N walk phases + fixed poses, OBJ per material.
#include <assimp/Importer.hpp>
#include <assimp/scene.h>
#include <assimp/postprocess.h>
#include <cstdio>
#include <cmath>
#include <functional>
#include <map>
#include <string>
#include <vector>
using namespace std; typedef aiMatrix4x4 M; typedef aiVector3D V; typedef aiQuaternion Q;
struct TR{Q q;V p;};
aiNode*root; map<string,TR> rest; map<string,M> G;
Q qat(aiNodeAnim*c,double t){unsigned n=c->mNumRotationKeys,i=0;while(i+1<n&&c->mRotationKeys[i+1].mTime<=t)i++;if(i+1>=n)return c->mRotationKeys[n-1].mValue;
 auto&a=c->mRotationKeys[i],&b=c->mRotationKeys[i+1];Q o;Q::Interpolate(o,a.mValue,b.mValue,(t-a.mTime)/(b.mTime-a.mTime));return o.Normalize();}
V pat(aiNodeAnim*c,double t){unsigned n=c->mNumPositionKeys,i=0;while(i+1<n&&c->mPositionKeys[i+1].mTime<=t)i++;if(i+1>=n)return c->mPositionKeys[n-1].mValue;
 auto&a=c->mPositionKeys[i],&b=c->mPositionKeys[i+1];float u=(t-a.mTime)/(b.mTime-a.mTime);return a.mValue+(b.mValue-a.mValue)*u;}
void fk(map<string,TR>&P){G.clear();function<void(aiNode*,M)>r=[&](aiNode*n,M m){string s=n->mName.C_Str();M l=n->mTransformation;if(P.count(s))l=M(V(1,1,1),P[s].q,P[s].p);m=m*l;G[s]=m;for(unsigned i=0;i<n->mNumChildren;i++)r(n->mChildren[i],m);};r(root,M());}
V org(string s){auto&m=G[s];return V(m.a4,m.b4,m.c4);}
Q rot(M m){V s,p;Q q;m.Decompose(s,q,p);return q;}
void aim(map<string,TR>&P,string b,string child,V d){fk(P);V c=(org(child)-org(b)).Normalize();d.Normalize();V ax=c^d;float s=ax.Length(),k=c*d;if(s<1e-5)return;Q r(ax/s,atan2(s,k));
 string par=root->FindNode(b.c_str())->mParent->mName.C_Str();Q pg=rot(G[par]),g=rot(G[b]);Q pc=pg;pc.Conjugate();P[b].q=(pc*(r*g)).Normalize();}
int main(int c,char**v){Assimp::Importer A,B;A.SetPropertyBool("IMPORT_FBX_PRESERVE_PIVOTS",false);B.SetPropertyBool("IMPORT_FBX_PRESERVE_PIVOTS",false);
 auto*a=A.ReadFile(v[1],aiProcess_Triangulate|aiProcess_JoinIdenticalVertices|aiProcess_LimitBoneWeights);auto*w=B.ReadFile(v[2],0);if(!a||!w)return 1;root=a->mRootNode;string out=v[3],pre=v[4];int N=atoi(v[5]);
 function<void(aiNode*)>cb=[&](aiNode*n){V s;TR t;n->mTransformation.Decompose(s,t.q,t.p);rest[n->mName.C_Str()]=t;for(unsigned i=0;i<n->mNumChildren;i++)cb(n->mChildren[i]);};cb(root);
 auto*an=w->mAnimations[0];map<string,aiNodeAnim*>ch;for(unsigned i=0;i<an->mNumChannels;i++)ch[an->mChannels[i]->mNodeName.C_Str()]=an->mChannels[i];
 int miss=0;for(auto&k:ch)if(!rest.count(k.first)){miss++;printf("no node %s\n",k.first.c_str());}
 double D=an->mDuration;V e0=pat(ch["Bip01"],0),e1=pat(ch["Bip01"],D);float stride=e1.z-e0.z;
 auto walk=[&](double t){auto P=rest;for(auto&k:ch)if(P.count(k.first)){P[k.first].q=qat(k.second,t);if(k.first=="Bip01"){V p=pat(k.second,t);p.z-=e0.z+stride*t/D;P[k.first].p=p;}}return P;};
 auto save=[&](map<string,TR>&P,string name){fk(P);float lo=1e9,hi=-1e9;vector<vector<V>>S;for(unsigned i=0;i<a->mNumMeshes;i++){auto*m=a->mMeshes[i];vector<V>o(m->mNumVertices);vector<float>W(m->mNumVertices);
   for(unsigned b=0;b<m->mNumBones;b++){auto*bn=m->mBones[b];M T=G[bn->mName.C_Str()]*bn->mOffsetMatrix;for(unsigned k=0;k<bn->mNumWeights;k++){auto&x=bn->mWeights[k];o[x.mVertexId]+=(T*m->mVertices[x.mVertexId])*x.mWeight;W[x.mVertexId]+=x.mWeight;}}
   for(unsigned k=0;k<o.size();k++){if(W[k]>0)o[k]/=W[k];lo=min(lo,o[k].y);hi=max(hi,o[k].y);}S.push_back(o);}
  const char*part[]={"body","head","opacity"};for(unsigned i=0;i<a->mNumMeshes;i++){auto*m=a->mMeshes[i];aiString mn;a->mMaterials[m->mMaterialIndex]->Get(AI_MATKEY_NAME,mn);string s=mn.C_Str(),q;for(auto z:part)if(s.find(z)!=string::npos)q=z;
   FILE*f=fopen((out+"/"+pre+"_"+name+"_"+q+".obj").c_str(),"w");for(auto&p:S[i])fprintf(f,"v %.4f %.4f %.4f\n",p.z/100,p.x/100,(p.y-lo)/100);for(unsigned k=0;k<m->mNumVertices;k++)fprintf(f,"vt %.5f %.5f\n",m->mTextureCoords[0][k].x,m->mTextureCoords[0][k].y);
   for(unsigned k=0;k<m->mNumFaces;k++){auto*t=m->mFaces[k].mIndices;if(m->mFaces[k].mNumIndices==3)fprintf(f,"f %u/%u %u/%u %u/%u\n",t[0]+1,t[0]+1,t[1]+1,t[1]+1,t[2]+1,t[2]+1);}fclose(f);}
  printf("%s_%s height %.3f lowest %.3f\n",pre.c_str(),name.c_str(),(hi-lo)/100,lo/100);};
 for(int i=0;i<N;i++){auto P=walk(D*i/N);char s[16];snprintf(s,16,"w%02d",i);save(P,s);}
 printf("stride %.3f m, cycle %.2f s, missing %d\n",stride/100,D/an->mTicksPerSecond,miss);
 auto st=rest;auto wk=walk(D*.25);for(auto&k:wk){auto&n=k.first;if(n.find("Finger")!=string::npos||n.find("Hand")!=string::npos||n.find("Arm")!=string::npos||n.find("Clavicle")!=string::npos)st[n]=k.second;}
 // x = the person's left, y up, z forward
 auto arm=[&](map<string,TR>&P,string s,V u,V f){aim(P,"Bip01 "+s+" UpperArm","Bip01 "+s+" Forearm",u);aim(P,"Bip01 "+s+" Forearm","Bip01 "+s+" Hand",f);};
 arm(st,"L",V(.18,-1,0),V(.08,-1,.12));arm(st,"R",V(-.18,-1,0),V(-.08,-1,.12));save(st,"stand");
 auto r=st;arm(r,"R",V(-.45,.6,.1),V(.02,1,.08));save(r,"raiseright");
 r=st;arm(r,"L",V(.45,.6,.1),V(-.02,1,.08));save(r,"raiseleft");
 auto p=st;arm(p,"R",V(-.9,-.1,.35),V(-.95,-.05,.3));save(p,"pointright");
 p=st;arm(p,"L",V(.9,-.1,.35),V(.95,-.05,.3));save(p,"pointleft");
 auto z=st;for(string s:{"L","R"}){float k=s=="L"?1:-1;aim(z,"Bip01 "+s+" Thigh","Bip01 "+s+" Calf",V(.12*k,-.05,1));aim(z,"Bip01 "+s+" Calf","Bip01 "+s+" Foot",V(0,-1,.05));arm(z,s,V(.15*k,-1,.25),V(-.05*k,-.3,1));}save(z,"sit");
}
