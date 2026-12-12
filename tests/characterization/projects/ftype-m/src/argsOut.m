function [o1, o2] = argsOut(a)
% argsOut Outputs declared in an output arguments block.
arguments (Output)
    o1 (1,1) double % the first output
    o2 (1,:) char {mustBeNonempty} % the second output
end
o1 = a;
o2 = 'y';
end
