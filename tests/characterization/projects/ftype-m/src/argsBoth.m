function out = argsBoth(x, varargin)
% argsBoth Input and output arguments blocks, and a repeating input.
arguments (Input)
    x double = 1 % the input
end
arguments (Input, Repeating)
    varargin
end
arguments (Output)
    out double % the output
end
out = x;
end
