import tomlkit
import os

class Variable_info:
    def __init__(self, show_name: str, map_name: str, pack_type: str, 
                 offset = 0, address = '', show_format = 'dec', mask = None):
        match pack_type:
            case 'uint16' | 'unsigned int':
                self.pack_type = 'H'
                self.mask_type = 'H'
                self.size_bit = 16
            case 'int16' | 'int':
                self.pack_type = 'h'
                self.mask_type = 'H'
                self.size_bit = 16
            case 'uint32' | 'unsigned long':
                self.pack_type = 'I'
                self.mask_type = 'I'
                self.size_bit = 32
            case 'int32' | 'long':
                self.pack_type = 'i'
                self.mask_type = 'I'
                self.size_bit = 32
            case 'uint64' | 'unsigned long long':
                self.pack_type = 'Q'
                self.mask_type = 'Q'
                self.size_bit = 64
            case 'int64' | 'long long':
                self.pack_type = 'q'
                self.mask_type = 'Q'
                self.size_bit = 64
            case 'float32' | 'float':
                self.pack_type = 'f'
                self.mask_type = 'I'
                self.size_bit = 32
            case 'float64' | 'double':
                self.pack_type = 'd'
                self.mask_type = 'Q'
                self.size_bit = 64
            case _:
                self.pack_type = '?'
                self.mask_type = '?'
                self.size_bit = -1

        self.show_name = show_name
        self.map_name = map_name
        self.offset = offset
        if isinstance(address, str) and ('0x' in address or '0X' in address):
            self.address = address
        elif isinstance(address, int):
            self.address = hex(address)
        else:
            self.address = ''
        self.show_format = show_format

        self.mask = None
        if mask == None:
            tmp_mask_num = 0
            if self.size_bit > 0:
                for i in range(self.size_bit):
                    tmp_mask_num |= 0b01 << i
                self.mask = tmp_mask_num
        else:
            self.mask = mask


class Variable_parser:
    def __init__(self):
        self.variable_toml_path = ''
        self.dict_variables_define = None
        self.list_all_variables: list[Variable_info] = []

    def set_toml_path(self, toml_path: str):
        self.variable_toml_path = toml_path


    def load_variables(self):
        if self.variable_toml_path == '' or (not os.path.exists(self.variable_toml_path)):
            return
        
        with open(self.variable_toml_path, 'r', encoding = 'utf-8') as f:
            self.dict_variables_define = tomlkit.parse(f.read())

    def expand_struct(self, var_names: list[str], var_struct: tomlkit.TOMLDocument, depth = 0, start_offsets = 0) -> list:
        expand_list = []
        new_var_names = var_names.copy()
        if depth > 10:
            return expand_list
        
        for sub_var_name in var_struct['parts'].keys():
            if var_struct['parts'][sub_var_name].get('is_struct', False):
                #嵌套结构体
                new_var_names.append(sub_var_name)
                expand_list.extend(self.expand_struct(new_var_names, var_struct['parts'][sub_var_name], depth + 1, start_offsets + var_struct.get('offset', 0)))
            else:
                tmp_info = Variable_info(
                        f'{".".join(var_names)}.{sub_var_name}', var_names[0], 
                            var_struct['parts'][sub_var_name].get('type', '?'),
                            offset = var_struct['parts'][sub_var_name].get('offset', 0) + start_offsets,
                            mask = var_struct['parts'][sub_var_name].get('mask', None),
                            address = var_struct['parts'][sub_var_name].get('address', ''),
                            show_format = var_struct['parts'][sub_var_name].get('format', 'dec'))
                if tmp_info.size_bit > 0:
                    expand_list.append(tmp_info)
                
        return expand_list

    def expand_variables(self):
        if self.dict_variables_define != None:
            self.list_all_variables.clear()
            for var_name in self.dict_variables_define.keys():
                if self.dict_variables_define[var_name].get('is_struct', False):
                    self.list_all_variables.extend(self.expand_struct([var_name], self.dict_variables_define[var_name]))

                else:
                    tmp_var_info = Variable_info(var_name, var_name, 
                                        pack_type = self.dict_variables_define[var_name].get('type', '?'),
                                        address = self.dict_variables_define[var_name].get('address', ''),
                                        show_format = self.dict_variables_define[var_name].get('format', 'dec'))
                    if tmp_var_info.size_bit > 0:
                        self.list_all_variables.append(tmp_var_info)

    def reload(self, toml_path = None) -> bool:
        file_state = False
        if toml_path != None:
            if os.path.exists(toml_path):
                file_state = True
            self.set_toml_path(toml_path)
            self.load_variables()
            self.expand_variables()
        return file_state

    def get_variables(self):
        return self.list_all_variables


if __name__ == '__main__':
    variable_parser = Variable_parser()
    variable_parser.set_toml_path('./variables.toml')
    variable_parser.load_variables()
    variable_parser.expand_variables()
    for i in variable_parser.list_all_variables:
        print(i.show_name)
        print(hex(i.mask))


















