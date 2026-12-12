function r = argsIn(a, b, opts)
% argsIn Inputs declared in an arguments block.
arguments
    a (1,1) double {mustBePositive} % the first input
    b char = 'x' % the second input, with a default
    opts.Name (1,1) string = "n" % a name-value argument
    opts.Count double = 3
end
r = a;
end
