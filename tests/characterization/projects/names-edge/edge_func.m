function [total, count] = edge_func(values, scale)
% EDGE_FUNC Sum the scaled values.
total = sum(values) * scale;
count = numel(values);
end
