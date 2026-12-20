classdef Point
    % POINT A class with constructor arguments.
    properties
        X % X The x coordinate.
    end
    methods
        function obj = Point(x, y, varargin)
            % POINT Make a point.
            obj.X = x;
        end
    end
end
