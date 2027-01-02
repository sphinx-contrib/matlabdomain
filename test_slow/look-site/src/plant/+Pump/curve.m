function h = curve(q)
% CURVE The head of a pump at flow Q, in the namespace Pump.
%
%   See also Pump
h = 20 - 0.5 * q.^2;
end
