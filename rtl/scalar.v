`timescale 1ns/1ps
`include "isa.vh"
// Five-stage reference pipeline. Memory is an external, asynchronous read
// interface. The STORE data write is made at the end of MEM.
module scalar(input clk,rst,input [31:0] inst0,inst1,mem_in,
  output reg [7:0] fetch,output [7:0] raddr,waddr,output we,output [31:0] wdata,
  output reg halted);
  reg [31:0] regs[0:31];
  reg [31:0] d,x,m,w,xa,xb,mres,wres;
  reg [7:0] dp,xp,mp,wp,ma;
  reg dv,xv,mv,wv,stop_fetch;
  reg [1:0] wait_x;
  wire [4:0] op=x[31:27],sa=x[21:17],sb=x[16:12],md=m[26:22],wd=w[26:22];
  wire [31:0] wb=(m[31:27]==`LOAD)?mem_in:mres;
  // Values in the MEM and WB stages take priority over the decoded copy.
  wire [31:0] a=(mv && md!=0 && md==sa)?wb:(wv && wd!=0 && wd==sa)?wres:xa;
  wire [31:0] b=(mv && md!=0 && md==sb)?wb:(wv && wd!=0 && wd==sb)?wres:xb;
  wire [31:0] alu,fp,ls;
  wire [7:0] target,exaddr;
  assign raddr=ma;
  wire jump;
  integer_unit iu(x,a,b,xp,alu,jump,target);
  fp_unit fu(op==`FMUL,a,b,fp);
  load_store lu(x,a,b,mem_in,exaddr,ls);
  assign we=mv && m[31:27]==`STORE;
  assign waddr=ma;
  assign wdata=mres;
  wire redirect=xv && jump;
  wire load_use=xv && op==`LOAD && x[26:22]!=0 && dv &&
    (x[26:22]==d[21:17] || x[26:22]==d[16:12]);
  wire busy=xv && wait_x!=0;
  wire issue0=dv && !busy && !load_use && !redirect;
  wire issue1=0,ret0=wv,ret1=0;
  wire [7:0] ip0=dp,ip1=0,rp0=wp,rp1=0;
  wire [31:0] ri0=w,ri1=0,rv0=wres,rv1=0;
  wire [7:0] ra0=waddr; // scoreboard uses actual store bus separately
  wire [2:0] unit0=(d[31:27]==`LOAD || d[31:27]==`STORE)?3:
                   (d[31:27]==`FADD || d[31:27]==`FMUL)?2:0;
  wire [2:0] unit1=0;
  wire [1:0] stall=redirect?3:busy?2:load_use?1:0;
  wire raw=0,war=0,waw=0;
  wire finish0=xv && !busy, finish1=0;
  wire [7:0] fp0=xp,fp1=0;
  wire [5:0] tag0={1'b0,d[26:22]},tag1=0;
  wire [31:0] da=wv && wd!=0 && wd==d[21:17]?wres:regs[d[21:17]];
  wire [31:0] db=wv && wd!=0 && wd==d[16:12]?wres:regs[d[16:12]];
  integer i;
  always @(posedge clk) begin
    if(rst) begin
      for(i=0;i<32;i=i+1) regs[i]<=0;
      fetch<=0; dv<=0; xv<=0; mv<=0; wv<=0; stop_fetch<=0; halted<=0;
      d<=0; x<=0; m<=0; w<=0; wait_x<=0;
      dp<=0; xp<=0; mp<=0; wp<=0; ma<=0; xa<=0; xb<=0; mres<=0; wres<=0;
    end else if(!halted) begin
      if(wv && wd!=0) regs[wd]<=wres;
      if(wv && w[31:27]==`HALT) halted<=1;
      wv<=mv; w<=m; wp<=mp; wres<=wb;
      mv<=finish0; m<=x; mp<=xp; ma<=exaddr;
      mres<=(op==`STORE)?ls:(op==`FADD || op==`FMUL)?fp:alu;
      if(busy) begin
        xa<=a; xb<=b; wait_x<=wait_x-1'b1;
      end else begin
        xv<=issue0;
        if(issue0) begin
          x<=d; xp<=dp; xa<=da; xb<=db;
          wait_x<=(d[31:27]==`FMUL)?2:(d[31:27]==`FADD)?1:0;
        end
        if(redirect) begin fetch<=target; dv<=0; stop_fetch<=0; end
        else if(!load_use) begin
          if(issue0 && d[31:27]==`HALT) begin dv<=0; stop_fetch<=1; end
          else if(!stop_fetch) begin
            d<=inst0; dp<=fetch; dv<=1; fetch<=fetch+1'b1;
          end
        end
      end
    end
  end
endmodule
