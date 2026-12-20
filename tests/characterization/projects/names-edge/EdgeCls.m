classdef EdgeCls
    % EDGECLS A root class.
    properties
        Width = 1  % The width.
    end
    methods
        function obj = EdgeCls(width)
            % EDGECLS Make one.
            obj.Width = width;
        end
        function area = grow(obj, factor)
            % GROW Scale the width.
            area = obj.Width * factor;
        end
    end
end
