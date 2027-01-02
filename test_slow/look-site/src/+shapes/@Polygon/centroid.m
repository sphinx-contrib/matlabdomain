function c = centroid(obj)
% CENTROID The mean of the corners. Sealed, as the classdef file declares it.
c = [mean(obj.X), mean(obj.Y)];
end
