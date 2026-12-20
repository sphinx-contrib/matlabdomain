classdef Box
    % BOX A box of the namespace.
    properties
        Width = 1 % Width of the box.
    end
    methods
        function v = volume(obj)
            % VOLUME Volume of the box.
            v = obj.Width ^ 3;
        end
    end
end
