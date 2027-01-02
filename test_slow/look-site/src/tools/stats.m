function [total, count] = stats(values, opts)
% STATS The sum and the number of VALUES.
%
%   [total, count] = stats(values) adds the values and counts them.
%   [total, count] = stats(values, Weights=w) weights them first.
%
%   The signature shows both outputs before the name.
arguments
    values (1,:) double  % The values to add
    opts.Weights (1,:) double = []  % One weight for each value
end
if ~isempty(opts.Weights)
    values = values .* opts.Weights;
end
total = sum(values);
count = numel(values);
end
