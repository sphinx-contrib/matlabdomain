classdef Cask
    % CASK MATLAB refuses it: it declares the method too.
    properties
        level = 1 % LEVEL The level of the cask.
    end
    methods
        value = level(obj)
    end
end
