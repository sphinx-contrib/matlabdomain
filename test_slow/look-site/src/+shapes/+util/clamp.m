function y = clamp(x, lo, hi)
% CLAMP Limit X to the range from LO to HI.
%
%   y = shapes.util.clamp(x, lo, hi)
%
%   See also shapes.util.Box, max, min
y = min(max(x, lo), hi);
end
