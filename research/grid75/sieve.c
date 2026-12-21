/* Exhaustive local exclusion around a collinearity-free subset.
   Build with cc -O3 sieve.c -o search. Run ./search core0.txt 8.
   k deletions leave m=150-n+k insertions. At most three insertions may see
   any intact original pair if there are at most three collinear triples.
   Enumerate increasing choices of m-3 clean insertions by branching on the
   endpoint removed from each intact pair. Pairs for one cell are disjoint.
   Duplicate branches are safe. Cells originally present never count as new.
   If a partial choice already makes the bound, fill all free deletions.
   Finally test the remaining cheap insertions by exact triple counts. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
enum {N=5625,MAX=150,S=75,MAXK=18};
typedef struct {int z,n;unsigned char a[75],b[75];} Item;
static int n,core[MAX],nm,taken[N],cut[MAX],K,m,want,cn,selected[MAX],state[MAX],values[N],choices[N],avail,mixup;
static Item options[N];
static unsigned long long rows,nodes,leaves,possible,visits;
static int triples(int a,int b,int c){return (a%75-b%75)*(c/75-b/75)==(c%75-b%75)*(a/75-b/75);}
static int cmp(const void* a,const void*b){return ((Item*)a)->n-((Item*)b)->n;}
static void insert(int start,int added,int budget){
 if(added==m){
  int score=0;for(int i=0;i<150;i++)for(int j=0;j<i;j++)for(int k=0;k<j;k++)score+=triples(state[i],state[j],state[k]);
  if(score!=3-budget)abort();
  printf("FOUND %d %d",K,score);for(int i=0;i<150;i++)printf(" %d",state[i]);puts("");fflush(stdout);exit(0);
 }
 for(int t=start;t<=avail-(m-added);t++){
  int z=choices[t],val=values[t];
  if(val>budget)continue;
  for(int j=n-K;j<n-K+added&&val<=budget;j++)for(int u=0;u<j;u++)val+=triples(z,state[j],state[u]);
  if(val>budget)continue;
  state[n-K+added]=z;insert(t+1,added+1,budget-val);
 }
}
static inline int hits(Item *p,int cap){
 int count=0;for(int y=0;y<p->n;y++)if(!(cut[p->a[y]]|cut[p->b[y]])&&++count>cap)break;
 return count;
}
static void check(){
 leaves++;
 int nr[4]={};avail=0;
 for(int i=0;i<nm&&options[i].n<=K+3;i++){
  int count=hits(&options[i],3);
  if(count<=3){nr[count]++;choices[avail]=options[i].z;values[avail++]=count;}
 }
 int left=m,total=0;
 for(int j=0;j<4;j++){int take=nr[j]<left?nr[j]:left;left-=take;total+=take*j;}
 if(left||total>3)return;
 possible++;int j=0;for(int i=0;i<n;i++)if(!cut[i])state[j++]=core[i];
 if(j!=n-K)abort();
 insert(0,0,3);
}
static void fill(int left,int at){
 if(left==0){check();return;}
 for(int i=at;i<=n-left;i++)if(!cut[i]){cut[i]=1;fill(left-1,i+1);cut[i]=0;}
}
static int pool[32][N],endp[32];
static void choose(int start,int rem,int clean);
static void enable(int i,int at,int rem,int clean){
 Item *p=options+i;
 for(int h=at;h<p->n;h++){
  int a=p->a[h],b=p->b[h];
  if(cut[a]|cut[b])continue;
  if(!rem)return;
  cut[a]=1;enable(i,h+1,rem-1,clean);cut[a]=0;
  cut[b]=1;enable(i,h+1,rem-1,clean);cut[b]=0;return;
 }
 choose(0,rem,clean+1);
}
static void choose(int start,int rem,int clean){
 nodes++;
 if(clean>=want){fill(rem,0);return;}
 if(!rem){
  for(int k=0;k<endp[clean];k++)if(!hits(options+pool[clean][k],0)&&++start>=want-clean){check();break;}
  return;
 }
 int eligible[N],size=0;
 for(int t=0;t<endp[clean];t++){
  int i=pool[clean][t];
  if(hits(options+i,rem)<=rem)eligible[size++]=i;
 }
 for(int j=0;j<=size-(want-clean);j++){
  int i=eligible[j];
  if(clean+1>=want){enable(i,0,rem,clean);continue;}
  // Every future clean point must be possible even under the optimistic
  // relaxation that deletes BOTH ends of each uncovered pair for one slot.
  Item *p=options+i;
  int a[150],q=0;
  for(int h=0;h<p->n;h++)if(!cut[p->a[h]]&&!cut[p->b[h]]){
    a[q++]=p->a[h];a[q++]=p->b[h];
  }
  int remain=rem-q/2;
  for(int t=0;t<q;t++)cut[a[t]]=1;
  int count=0;
  for(int t=j+1;t<size;t++)if(hits(options+eligible[t],remain)<=remain)pool[clean+1][count++]=eligible[t];
  for(int t=0;t<q;t++)cut[a[t]]=0;
  endp[clean+1]=count;
  if(count>=want-clean-1)enable(i,0,rem,clean);
 }
}
int main(int argc,char**argv){
 if(argc!=3||!freopen(argv[1],"r",stdin))return 1;
 int a;while(scanf("%d",&a)==1){if(a<0||a>=N||n>=150||taken[a])abort();taken[a]=1;core[n++]=a;}
 if(n<140||n>148||atoi(argv[2])>MAXK)return 2;
 for(int i=0;i<N;i++){
  Item *v=options+nm;v->z=i;
  for(int j=0;j<n;j++)for(int k=0;k<j;k++)if(core[j]!=i&&core[k]!=i&&triples(i,core[j],core[k])){
   if(taken[i]||v->n>=75)abort();
   v->a[v->n]=j;v->b[v->n++]=k;
  }
  if(!taken[i])nm++;
 }
 qsort(options,nm,sizeof(Item),cmp);
 for(K=0;K<=atoi(argv[2]);K++){
  cn=0;while(cn<nm&&options[cn].n<=K)cn++;
  nodes=leaves=possible=0;
  m=150-n+K;want=m-3;
  endp[0]=cn;for(int i=0;i<cn;i++)pool[0][i]=i;
  choose(0,K,0);
  printf("excluded k=%d nodes=%llu leaves=%llu candidates=%llu\n",K,nodes,leaves,possible);fflush(stdout);
 }
}
