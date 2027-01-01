function validate(obj)
% VALIDATE Error unless X and Y have one length. Private, as the classdef
% file declares it.
assert(numel(obj.X) == numel(obj.Y));
end
