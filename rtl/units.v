`timescale 1ns/1ps
`include "isa.vh"
module integer_unit(input [31:0] ins,a,b, input [7:0] pc,
                    output reg [31:0] value, output reg taken, output [7:0] target);
  wire [31:0] imm={{20{ins[11]}},ins[11:0]};
  assign target=pc+8'd1+imm[7:0];
  always @* begin
    taken=0; value=0;
    case(ins[31:27])
      `ADD: value=a+b;
      `SUB: value=a-b;
      `ANDR: value=a&b;
      `ORR: value=a|b;
      `SHL: value=a<<b[4:0];
      `SHR: value=a>>b[4:0];
      `ADDI: value=a+imm;
      `MUL: value=a*b;
      `MULI: value=a*imm;
      `BLE: taken=($signed(a)<=$signed(b));
      `BLT: taken=($signed(a)<$signed(b));
      `BEQ: taken=(a==b);
      `BGEZ: taken=!a[31];
      `JMP: taken=1;
      default: value=0;
    endcase
  end
endmodule

// Simplified binary32, finite normal inputs or zero. Truncate magnitude,
// flush underflow, saturate overflow. Keep both aligned operands exactly
// for exponent gaps <= 25. A tiny subtraction can cross a binade boundary.
module fp_unit(input mul, input [31:0] a,b, output reg [31:0] value);
  wire swap=a[30:0]<b[30:0];
  wire [31:0] hi=swap?b:a, lo=swap?a:b;
  wire [23:0] mh={1'b1,hi[22:0]}, ml={1'b1,lo[22:0]};
  wire [7:0] gap=hi[30:23]-lo[30:23];
  reg [47:0] prod;
  reg [49:0] u,v,z;
  reg signbit;
  integer e,k;
  always @* begin
    prod=mh*ml;
    u={1'b0,mh,25'b0};
    v={1'b0,ml,25'b0} >> gap;
    if(gap>25) v=1; // sticky bit for subtraction
    z=0; e=0; signbit=hi[31]; value=0;
    if(mul) begin
      signbit=a[31]^b[31];
      e={24'b0,a[30:23]}+{24'b0,b[30:23]}-127;
      z={prod,2'b0};
      if(!a[30:23] || !b[30:23]) z=0;
    end else begin
      if(!lo[30:23]) v=0;
      e={24'b0,hi[30:23]};
      z=(hi[31]==lo[31])?u+v:u-v;
    end
    if(z[49]) begin z=z>>1; e=e+1; end
    for(k=0;k<25;k=k+1)
      if(z!=0 && !z[48]) begin z=z<<1; e=e-1; end
    if(z==0 || e<=0) value=0;
    else if(e>=255) value={signbit,8'hfe,23'h7fffff};
    else value={signbit,e[7:0],z[47:25]};
  end
endmodule

module load_store(input [31:0] ins,base,data,mem_in,
                  output [7:0] addr,output [31:0] value);
  assign addr=base[7:0]+ins[7:0];
  assign value=(ins[31:27]==`STORE)?data:mem_in;
endmodule

module pair_check(input [31:0] first,second,output raw,war,waw);
  wire [4:0] d=first[26:22], e=second[26:22];
  assign raw=d!=0 && (d==second[21:17] || d==second[16:12]);
  assign war=e!=0 && (e==first[21:17] || e==first[16:12]);
  assign waw=d!=0 && d==e;
endmodule
