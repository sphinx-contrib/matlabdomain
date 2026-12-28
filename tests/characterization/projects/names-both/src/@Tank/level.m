function [value, time] = level(obj, time)
% LEVEL The level after some time.
value = obj.level - time;
end
