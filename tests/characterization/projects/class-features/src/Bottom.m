classdef Bottom < Left & Right & matlab.mixin.Copyable
    % BOTTOM The bottom of the diamond.
    properties
        bottomProp % BOTTOMPROP A property of Bottom.
    end
    methods
        function obj = Bottom()
            % BOTTOM The constructor of Bottom.
        end
        function jump(obj)
            % JUMP Bottom jumps.
        end
    end
end
